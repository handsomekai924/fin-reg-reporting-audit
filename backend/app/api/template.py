from flask import Blueprint, request

from . import fail, ok, require_roles
from ..services import template as service
from ..services.template import ValidationError

bp = Blueprint("template", __name__)

READ_ROLES = ("reporter", "admin", "reviewer", "approver", "auditor")
WRITE_ROLES = ("reporter", "admin")


@bp.errorhandler(ValidationError)
def handle_validation_error(error):
    return fail(str(error), 40001, 400)


def _payload():
    return request.get_json(silent=True) or {}


def _template_or_none(template_id):
    template = service.get_template(template_id)
    if template is None:
        return None, fail("模板不存在", 40401, 404)
    return template, None


@bp.get("/templates")
@require_roles(*READ_ROLES)
def list_templates():
    templates = service.list_templates(
        status=request.args.get("status"),
        keyword=request.args.get("keyword"),
    )
    return ok([template.to_dict() for template in templates])


@bp.post("/templates")
@require_roles(*WRITE_ROLES)
def create_template():
    template = service.create_template(_payload())
    return ok(template.to_dict(with_items=True), "created")


@bp.get("/templates/<int:template_id>")
@require_roles(*READ_ROLES)
def get_template(template_id):
    template, error = _template_or_none(template_id)
    if error:
        return error
    return ok(template.to_dict(with_items=True))


@bp.put("/templates/<int:template_id>")
@require_roles(*WRITE_ROLES)
def update_template(template_id):
    template, error = _template_or_none(template_id)
    if error:
        return error
    template = service.update_template(template, _payload())
    return ok(template.to_dict(with_items=True))


@bp.delete("/templates/<int:template_id>")
@require_roles(*WRITE_ROLES)
def delete_template(template_id):
    template, error = _template_or_none(template_id)
    if error:
        return error
    service.delete_template(template)
    return ok(None)


@bp.post("/templates/<int:template_id>/items")
@require_roles(*WRITE_ROLES)
def add_item(template_id):
    template, error = _template_or_none(template_id)
    if error:
        return error
    item = service.add_item(template, _payload())
    return ok(item.to_dict(), "created")


@bp.put("/templates/<int:template_id>/items/<int:item_id>")
@require_roles(*WRITE_ROLES)
def update_item(template_id, item_id):
    template, error = _template_or_none(template_id)
    if error:
        return error
    item = service.get_item(template, item_id)
    if item is None:
        return fail("数据项不存在", 40402, 404)
    item = service.update_item(template, item, _payload())
    return ok(item.to_dict())


@bp.delete("/templates/<int:template_id>/items/<int:item_id>")
@require_roles(*WRITE_ROLES)
def delete_item(template_id, item_id):
    template, error = _template_or_none(template_id)
    if error:
        return error
    item = service.get_item(template, item_id)
    if item is None:
        return fail("数据项不存在", 40402, 404)
    service.delete_item(item)
    return ok(None)


@bp.post("/templates/<int:template_id>/publish")
@require_roles(*WRITE_ROLES)
def publish_template(template_id):
    template, error = _template_or_none(template_id)
    if error:
        return error
    template = service.publish_template(template)
    return ok(template.to_dict(with_items=True))


@bp.post("/templates/<int:template_id>/clone")
@require_roles(*WRITE_ROLES)
def clone_template(template_id):
    template, error = _template_or_none(template_id)
    if error:
        return error
    cloned = service.clone_template(template)
    return ok(cloned.to_dict(with_items=True), "created")


@bp.get("/periods")
@require_roles(*READ_ROLES)
def list_periods():
    template_id = request.args.get("template_id", type=int)
    year = request.args.get("year", type=int)
    periods = service.list_periods(template_id=template_id, year=year)
    return ok([period.to_dict() for period in periods])


@bp.post("/periods/generate")
@require_roles(*WRITE_ROLES)
def generate_periods():
    data = _payload()
    template, error = _template_or_none(data.get("template_id"))
    if error:
        return error
    year = data.get("year")
    try:
        year = int(year)
    except (TypeError, ValueError):
        return fail("年份不能为空", 40002, 400)
    created, skipped = service.generate_periods(template, year)
    return ok({"created": created, "skipped": skipped})
