import ast
import re
import time
from datetime import date, datetime, timezone
from decimal import Decimal

from ..extensions import db
from ..models.report import ReportInstance
from ..models.rule import (
    RectificationTask,
    ValidationIssue,
    ValidationResult,
    ValidationRule,
)
from ..models.template import TemplateItem
from ..services.extract import aggregate_item

RULE_TYPES = ("required", "threshold", "balance", "cross_table", "enum", "regex")
TASK_STATUSES = ("OPEN", "IN_PROGRESS", "RESOLVED", "CLOSED")

ALLOWED_NODES = (
    ast.Expression,
    ast.BinOp,
    ast.UnaryOp,
    ast.Compare,
    ast.BoolOp,
    ast.Name,
    ast.Constant,
    ast.Load,
    ast.Add,
    ast.Sub,
    ast.Mult,
    ast.Div,
    ast.Mod,
    ast.Gt,
    ast.GtE,
    ast.Lt,
    ast.LtE,
    ast.Eq,
    ast.NotEq,
    ast.And,
    ast.Or,
    ast.USub,
    ast.UAdd,
)


class ValidationError(Exception):
    pass


def _utcnow():
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _expression_names(expression):
    tree = ast.parse(expression, mode="eval")
    return {node.id for node in ast.walk(tree) if isinstance(node, ast.Name)}


def _evaluate(expression, values):
    tree = ast.parse(expression, mode="eval")
    for node in ast.walk(tree):
        if not isinstance(node, ALLOWED_NODES):
            raise ValidationError("表达式包含不允许的语法")
    environment = {key: float(value) for key, value in values.items()}
    return eval(compile(tree, "<rule>", "eval"), {"__builtins__": {}}, environment)


def _issue(rule, item_code, actual, expected, deviation, message, severity):
    return {
        "item_code": item_code,
        "actual": str(actual),
        "expected": str(expected),
        "deviation": str(deviation),
        "message": message,
        "severity": severity,
    }


def _run_rule(rule, instance, cells):
    values = {}
    for code, cell in cells.items():
        if cell.value is not None:
            values[code] = Decimal(str(cell.value))

    if rule.rule_type == "required":
        cell = cells.get(rule.item_code)
        if cell is None or (cell.value is None and not cell.value_text):
            return [
                _issue(
                    rule,
                    rule.item_code,
                    "",
                    "非空",
                    "",
                    f"数据项 {rule.item_code} 未填报",
                    rule.severity,
                )
            ]
        return []

    if rule.rule_type in ("threshold", "balance"):
        if not rule.expression:
            return []
        missing = _expression_names(rule.expression) - set(values)
        if missing:
            return [
                _issue(
                    rule,
                    sorted(missing)[0],
                    "",
                    "已填报",
                    "",
                    f"缺少数据项 {', '.join(sorted(missing))}",
                    rule.severity,
                )
            ]
        result = _evaluate(rule.expression, values)
        first_name = sorted(_expression_names(rule.expression))[0]
        actual = values[first_name]

        if rule.rule_type == "threshold":
            if not result:
                return [
                    _issue(
                        rule,
                        first_name,
                        actual,
                        "满足表达式",
                        "",
                        f"数值 {actual} 不满足 {rule.expression}",
                        rule.severity,
                    )
                ]
            return []

        tolerance = Decimal(str(rule.tolerance or 0))
        difference = Decimal(str(result))
        if abs(difference) > tolerance:
            return [
                _issue(
                    rule,
                    first_name,
                    actual,
                    actual - difference,
                    difference,
                    f"勾稽差额 {difference} 超过容差 {tolerance}",
                    rule.severity,
                )
            ]
        return []

    if rule.rule_type == "cross_table":
        cell = cells.get(rule.item_code)
        if cell is None:
            return []
        item = TemplateItem.query.filter_by(
            template_id=instance.template_id, item_code=rule.item_code
        ).first()
        if item is None:
            return []
        expected = aggregate_item(item, instance.period_value, instance.org_code)
        actual = Decimal(str(cell.value or 0))
        tolerance = Decimal(str(rule.tolerance or 0))
        difference = actual - expected
        if abs(difference) > tolerance:
            return [
                _issue(
                    rule,
                    rule.item_code,
                    actual,
                    expected,
                    difference,
                    f"报表值 {actual} 与源数据 {expected} 差额 {difference}",
                    rule.severity,
                )
            ]
        return []

    if rule.rule_type == "enum":
        cell = cells.get(rule.item_code)
        if cell is None:
            return []
        allowed = [value.strip() for value in (rule.expression or "").split(",") if value.strip()]
        actual = cell.value_text or (str(cell.value) if cell.value is not None else "")
        if actual not in allowed:
            return [
                _issue(
                    rule,
                    rule.item_code,
                    actual,
                    "/".join(allowed),
                    "",
                    f"取值 {actual} 不在允许范围",
                    rule.severity,
                )
            ]
        return []

    if rule.rule_type == "regex":
        cell = cells.get(rule.item_code)
        if cell is None:
            return []
        actual = cell.value_text or ""
        if rule.expression and not re.fullmatch(rule.expression, actual):
            return [
                _issue(
                    rule,
                    rule.item_code,
                    actual,
                    rule.expression,
                    "",
                    "格式不匹配",
                    rule.severity,
                )
            ]
        return []

    return []


def validate_instance(instance):
    cells = {cell.item_code: cell for cell in instance.cells}
    rules = ValidationRule.query.filter_by(enabled=True).all()
    results = []

    for rule in rules:
        if rule.template_id and rule.template_id != instance.template_id:
            continue
        started = time.perf_counter()
        issues = _run_rule(rule, instance, cells)
        duration = int((time.perf_counter() - started) * 1000)

        result = ValidationResult(
            instance_id=instance.id,
            rule_id=rule.id,
            rule_code=rule.code,
            rule_name=rule.name,
            severity=rule.severity,
            status="FAILED" if issues else "PASSED",
            issue_count=len(issues),
            duration_ms=duration,
        )
        db.session.add(result)
        db.session.flush()

        for payload in issues:
            db.session.add(
                ValidationIssue(
                    result_id=result.id,
                    instance_id=instance.id,
                    rule_code=rule.code,
                    item_code=payload["item_code"],
                    severity=payload["severity"],
                    actual=payload["actual"],
                    expected=payload["expected"],
                    deviation=payload["deviation"],
                    message=payload["message"],
                )
            )
        results.append(result)

    db.session.commit()
    return results


def latest_results(instance_id):
    return (
        ValidationResult.query.filter_by(instance_id=instance_id)
        .order_by(ValidationResult.id.desc())
        .all()
    )


def list_issues(instance_id):
    return (
        ValidationIssue.query.filter_by(instance_id=instance_id)
        .order_by(ValidationIssue.id.desc())
        .all()
    )


def create_task(issue, assignee, due_date):
    existing = RectificationTask.query.filter_by(issue_id=issue.id).first()
    if existing:
        return existing
    parsed_due = None
    if due_date:
        try:
            parsed_due = date.fromisoformat(due_date)
        except ValueError:
            raise ValidationError("日期格式应为 YYYY-MM-DD")
    task = RectificationTask(
        issue_id=issue.id,
        instance_id=issue.instance_id,
        source="VALIDATION",
        reason=issue.message,
        assignee=assignee or "",
        due_date=parsed_due,
    )
    db.session.add(task)
    db.session.commit()
    return task


def list_tasks(assignee=None):
    query = RectificationTask.query
    if assignee:
        query = query.filter_by(assignee=assignee)
    return query.order_by(RectificationTask.id.desc()).all()


def update_task(task, data):
    status = data.get("status")
    if status is not None:
        if status not in TASK_STATUSES:
            raise ValidationError("不支持的任务状态")
        task.status = status
        if status in ("RESOLVED", "CLOSED"):
            task.closed_at = _utcnow()
    if "assignee" in data:
        task.assignee = data.get("assignee") or ""
    if "due_date" in data:
        value = data.get("due_date")
        if value:
            try:
                task.due_date = date.fromisoformat(value)
            except ValueError:
                raise ValidationError("日期格式应为 YYYY-MM-DD")
        else:
            task.due_date = None
    if "resolution" in data:
        task.resolution = data.get("resolution") or ""
    db.session.commit()
    return task


def create_rule(data):
    code = (data.get("code") or "").strip()
    name = (data.get("name") or "").strip()
    rule_type = data.get("rule_type") or "threshold"
    if not code or not name:
        raise ValidationError("规则编码和名称不能为空")
    if rule_type not in RULE_TYPES:
        raise ValidationError("不支持的规则类型")
    if ValidationRule.query.filter_by(code=code).first():
        raise ValidationError("规则编码已存在")

    rule = ValidationRule(
        code=code,
        name=name,
        rule_type=rule_type,
        severity=(data.get("severity") or "ERROR").upper(),
        template_id=data.get("template_id"),
        item_code=(data.get("item_code") or "").strip(),
        expression=data.get("expression") or "",
        tolerance=Decimal(str(data.get("tolerance") or 0)),
        enabled=bool(data.get("enabled", True)),
    )
    db.session.add(rule)
    db.session.commit()
    return rule


def update_rule(rule, data):
    if "name" in data:
        rule.name = (data.get("name") or "").strip()
    if "rule_type" in data:
        if data.get("rule_type") not in RULE_TYPES:
            raise ValidationError("不支持的规则类型")
        rule.rule_type = data.get("rule_type")
    if "severity" in data:
        rule.severity = (data.get("severity") or "ERROR").upper()
    if "template_id" in data:
        rule.template_id = data.get("template_id")
    if "item_code" in data:
        rule.item_code = (data.get("item_code") or "").strip()
    if "expression" in data:
        rule.expression = data.get("expression") or ""
    if "tolerance" in data:
        rule.tolerance = Decimal(str(data.get("tolerance") or 0))
    if "enabled" in data:
        rule.enabled = bool(data.get("enabled"))
    db.session.commit()
    return rule


def create_receipt_task(instance_id, receipt_id, assignee, due_date, reason):
    parsed_due = None
    if due_date:
        try:
            parsed_due = date.fromisoformat(due_date)
        except ValueError:
            raise ValidationError("日期格式应为 YYYY-MM-DD")
    task = RectificationTask(
        issue_id=None,
        receipt_id=receipt_id,
        instance_id=instance_id,
        source="RECEIPT",
        reason=reason or "",
        assignee=assignee or "",
        due_date=parsed_due,
    )
    db.session.add(task)
    db.session.commit()
    return task
