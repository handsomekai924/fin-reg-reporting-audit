from flask import Blueprint, request

from . import fail, ok, require_roles
from ..extensions import db
from ..models.report import ReportInstance
from ..models.rule import RectificationTask, ValidationIssue, ValidationRule
from ..services import validate as service
from ..services.validate import ValidationError

bp = Blueprint("rule", __name__)

READ_ROLES = ("reporter", "admin", "reviewer", "approver", "auditor")
WRITE_ROLES = ("reporter", "admin")


@bp.errorhandler(ValidationError)
def handle_validation_error(error):
    return fail(str(error), 40001, 400)


def _payload():
    return request.get_json(silent=True) or {}


@bp.get("/rules")
@require_roles(*READ_ROLES)
def list_rules():
    rules = ValidationRule.query.order_by(ValidationRule.id.desc()).all()
    return ok([rule.to_dict() for rule in rules])


@bp.post("/rules")
@require_roles(*WRITE_ROLES)
def create_rule():
    rule = service.create_rule(_payload())
    return ok(rule.to_dict(), "created")


@bp.put("/rules/<int:rule_id>")
@require_roles(*WRITE_ROLES)
def update_rule(rule_id):
    rule = db.session.get(ValidationRule, rule_id)
    if rule is None:
        return fail("规则不存在", 40405, 404)
    rule = service.update_rule(rule, _payload())
    return ok(rule.to_dict())


@bp.delete("/rules/<int:rule_id>")
@require_roles(*WRITE_ROLES)
def delete_rule(rule_id):
    rule = db.session.get(ValidationRule, rule_id)
    if rule is None:
        return fail("规则不存在", 40405, 404)
    db.session.delete(rule)
    db.session.commit()
    return ok(None)


@bp.post("/reports/<int:instance_id>/validate")
@require_roles(*WRITE_ROLES)
def validate_report(instance_id):
    instance = db.session.get(ReportInstance, instance_id)
    if instance is None:
        return fail("报表不存在", 40404, 404)
    results = service.validate_instance(instance)
    return ok([result.to_dict() for result in results])


@bp.get("/reports/<int:instance_id>/validation")
@require_roles(*READ_ROLES)
def get_validation(instance_id):
    results = service.latest_results(instance_id)
    issues = service.list_issues(instance_id)
    return ok(
        {
            "results": [result.to_dict() for result in results],
            "issues": [issue.to_dict() for issue in issues],
        }
    )


@bp.get("/reports/<int:instance_id>/issues")
@require_roles(*READ_ROLES)
def get_issues(instance_id):
    issues = service.list_issues(instance_id)
    return ok([issue.to_dict() for issue in issues])


@bp.post("/issues/<int:issue_id>/tasks")
@require_roles(*WRITE_ROLES)
def create_task(issue_id):
    issue = db.session.get(ValidationIssue, issue_id)
    if issue is None:
        return fail("问题不存在", 40406, 404)
    data = _payload()
    task = service.create_task(issue, data.get("assignee"), data.get("due_date"))
    return ok(task.to_dict(), "created")


@bp.get("/tasks")
@require_roles(*READ_ROLES)
def list_tasks():
    tasks = service.list_tasks(request.args.get("assignee"))
    return ok([task.to_dict() for task in tasks])


@bp.patch("/tasks/<int:task_id>")
@require_roles(*WRITE_ROLES)
def update_task(task_id):
    task = db.session.get(RectificationTask, task_id)
    if task is None:
        return fail("整改任务不存在", 40407, 404)
    task = service.update_task(task, _payload())
    return ok(task.to_dict())
