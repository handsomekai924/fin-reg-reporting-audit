from flask import Blueprint, request

from . import fail, ok, require_roles
from ..services import generate as service
from ..services.template import get_template

bp = Blueprint("report", __name__)

READ_ROLES = ("reporter", "admin", "reviewer", "approver", "auditor")
WRITE_ROLES = ("reporter", "admin")


@bp.post("/reports/generate")
@require_roles(*WRITE_ROLES)
def generate_report():
    data = request.get_json(silent=True) or {}
    template = get_template(data.get("template_id"))
    if template is None:
        return fail("模板不存在", 40401, 404)

    period_value = (data.get("period_value") or "").strip()
    if not period_value:
        return fail("期次不能为空", 40002, 400)

    try:
        instance = service.generate_report(
            template, period_value, data.get("org_code") or "DEMO001"
        )
    except service.ValidationError as error:
        return fail(str(error), 40003, 400)

    return ok(instance.to_dict(with_cells=True), "created")


@bp.get("/reports")
@require_roles(*READ_ROLES)
def list_reports():
    instances = service.list_instances(
        template_id=request.args.get("template_id", type=int),
        period_value=request.args.get("period_value"),
    )
    return ok([instance.to_dict() for instance in instances])


@bp.get("/reports/<int:instance_id>")
@require_roles(*READ_ROLES)
def get_report(instance_id):
    instance = service.get_instance(instance_id)
    if instance is None:
        return fail("报表不存在", 40404, 404)
    return ok(instance.to_dict(with_cells=True))
