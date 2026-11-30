from flask import Blueprint, jsonify, request, send_file

from . import fail, ok, require_roles
from ..extensions import db
from ..models.report import ReportInstance
from ..services import audit as service
from ..services import export as export_service

bp = Blueprint("audit", __name__)

READ_ROLES = ("reporter", "admin", "reviewer", "approver", "auditor")


@bp.after_app_request
def log_write_request(response):
    if request.method in ("GET", "HEAD", "OPTIONS"):
        return response
    try:
        service.record(
            actor=request.headers.get("X-User") or request.headers.get("X-Role", ""),
            role=request.headers.get("X-Role", ""),
            action=f"{request.method} {request.path}",
            object_type="http",
            object_id="",
            detail=f"status={response.status_code}",
            ip=request.remote_addr or "",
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
        limit=request.args.get("limit", 200, type=int),
    )
    return ok([log.to_dict() for log in logs])


@bp.get("/reports/<int:instance_id>/lineage")
@require_roles(*READ_ROLES)
def get_lineage(instance_id):
    item_code = request.args.get("item_code")
    if not item_code:
        return fail("数据项编码不能为空", 40009, 400)
    data = export_service.lineage(instance_id, item_code)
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
    service.record(
        actor=request.headers.get("X-Role", ""),
        role=request.headers.get("X-Role", ""),
        action="report.export",
        object_type="report_instance",
        object_id=instance.id,
        detail=f"{instance.template_code} {instance.period_value}",
        ip=request.remote_addr or "",
    )
    return send_file(
        buffer,
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        as_attachment=True,
        download_name=f"report_{instance.id}.xlsx",
    )
