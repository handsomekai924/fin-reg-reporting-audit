from flask import Blueprint, request, send_file

from . import current_identity, fail, ok, require_roles
from ..extensions import db
from ..models.report import ReportInstance
from ..services import audit as service
from ..services import export as export_service

bp = Blueprint("audit", __name__)

READ_ROLES = ("reporter", "admin", "reviewer", "approver", "auditor")

# 业务动作映射：端点 -> 业务动作、对象类型、对象主键来源
BUSINESS_ACTIONS = {
    "api.template.create_template": ("创建模板", "report_template", "json:data.id"),
    "api.template.update_template": ("修改模板", "report_template", "view:template_id"),
    "api.template.delete_template": ("删除模板", "report_template", "view:template_id"),
    "api.template.publish_template": ("发布模板", "report_template", "view:template_id"),
    "api.template.clone_template": ("模板升版", "report_template", "json:data.id"),
    "api.template.add_item": ("新增数据项", "template_item", "json:data.id"),
    "api.template.update_item": ("修改数据项", "template_item", "view:item_id"),
    "api.template.delete_item": ("删除数据项", "template_item", "view:item_id"),
    "api.template.generate_periods": ("生成报送期次", "reporting_period", ""),
    "api.report.generate_report": ("生成监管报表", "report_instance", "json:data.id"),
    "api.rule.create_rule": ("新增校验规则", "validation_rule", "json:data.id"),
    "api.rule.update_rule": ("修改校验规则", "validation_rule", "view:rule_id"),
    "api.rule.delete_rule": ("删除校验规则", "validation_rule", "view:rule_id"),
    "api.rule.validate_report": ("执行规则校验", "report_instance", "view:instance_id"),
    "api.rule.create_task": ("生成整改任务", "rectification_task", "json:data.id"),
    "api.rule.update_task": ("处理整改任务", "rectification_task", "view:task_id"),
    "api.workflow.create_version": ("创建报送版本", "report_version", "json:data.id"),
    "api.workflow.submit_review": ("提交复核", "report_version", "view:version_id"),
    "api.workflow.approve": ("审批通过", "report_version", "view:version_id"),
    "api.workflow.reject": ("审批退回", "report_version", "view:version_id"),
    "api.workflow.submit": ("报送监管", "report_submission", "json:data.submission.id"),
    "api.audit.export_report": ("导出报表", "report_instance", "view:instance_id"),
}


def _read_path(payload, path):
    value = payload
    for part in path.split("."):
        if not isinstance(value, dict):
            return ""
        value = value.get(part)
    return "" if value is None else value


def _object_id(source, response):
    if not source:
        return ""
    kind, _, path = source.partition(":")
    if kind == "view":
        return (request.view_args or {}).get(path, "")
    if kind == "json":
        payload = response.get_json(silent=True) or {}
        return _read_path(payload, path)
    return ""


def _detail(response, action):
    payload = response.get_json(silent=True) or {}
    data = payload.get("data")
    if action == "生成报送期次" and isinstance(data, dict):
        return f"新增 {data.get('created', 0)} 个，跳过 {data.get('skipped', 0)} 个"
    if action == "报送监管" and isinstance(data, dict):
        receipt = data.get("receipt") or {}
        return f"回执 {receipt.get('result', '')} {receipt.get('receipt_no', '')}".strip()
    if action == "执行规则校验" and isinstance(data, list):
        failed = sum(1 for item in data if item.get("status") == "FAILED")
        return f"执行 {len(data)} 条规则，失败 {failed} 条"
    return ""


@bp.after_app_request
def log_business_action(response):
    spec = BUSINESS_ACTIONS.get(request.endpoint)
    if spec is None:
        return response

    action, object_type, id_source = spec
    role, username = current_identity()
    status = response.status_code

    try:
        service.record(
            actor=username or role or "anonymous",
            role=role or "",
            action=action,
            object_type=object_type,
            object_id=_object_id(id_source, response),
            detail=_detail(response, action),
            ip=request.remote_addr or "",
            result="SUCCESS" if status < 400 else "FAILED",
        )
    except Exception:
        db.session.rollback()
    return response


@bp.get("/audit/logs")
@require_roles("auditor", "admin")
def list_logs():
    logs = service.list_logs(
        actor=request.args.get("actor"),
        action=request.args.get("action"),
        result=request.args.get("result"),
        limit=request.args.get("limit", 200, type=int),
    )
    return ok([log.to_dict() for log in logs])


@bp.get("/reports/<int:instance_id>/provenance")
@require_roles(*READ_ROLES)
def get_provenance(instance_id):
    item_code = request.args.get("item_code")
    if not item_code:
        return fail("数据项编码不能为空", 40009, 400)
    data = export_service.provenance(instance_id, item_code)
    if data is None:
        return fail("未找到该数据项的来源", 40409, 404)
    return ok(data)


@bp.get("/reports/<int:instance_id>/export")
@require_roles(*READ_ROLES)
def export_report(instance_id):
    instance = db.session.get(ReportInstance, instance_id)
    if instance is None:
        return fail("报表不存在", 40404, 404)

    headers = ["数据项编码", "数据项名称", "数值", "单位"]
    rows = [
        [cell.item_code, cell.item_name, str(cell.value or ""), cell.unit]
        for cell in instance.cells
    ]
    buffer = export_service.build_workbook(
        f"{instance.template_code}-{instance.period_value}", headers, rows
    )
    return send_file(
        buffer,
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        as_attachment=True,
        download_name=f"report_{instance.id}.xlsx",
    )
