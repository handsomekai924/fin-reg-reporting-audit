from flask import Blueprint, request

from . import fail, ok, require_roles
from ..services import item as service
from ..services.item import ValidationError

bp = Blueprint("item", __name__)

READ_ROLES = ("reporter", "admin", "reviewer", "approver", "auditor")
WRITE_ROLES = ("reporter", "admin")


@bp.errorhandler(ValidationError)
def handle_validation_error(error):
    return fail(str(error), 40010, 400)


@bp.get("/items")
@require_roles(*READ_ROLES)
def list_items():
    items = service.list_items(request.args.get("keyword"))
    return ok([item.to_dict() for item in items])


@bp.post("/items")
@require_roles(*WRITE_ROLES)
def create_item():
    item = service.create_item(request.get_json(silent=True) or {})
    return ok(item.to_dict(), "created")


@bp.get("/items/<int:item_id>")
@require_roles(*READ_ROLES)
def get_item(item_id):
    item = service.get_item(item_id)
    if item is None:
        return fail("指标不存在", 40410, 404)
    return ok(item.to_dict())


@bp.put("/items/<int:item_id>")
@require_roles(*WRITE_ROLES)
def update_item(item_id):
    item = service.get_item(item_id)
    if item is None:
        return fail("指标不存在", 40410, 404)
    item = service.update_item(item, request.get_json(silent=True) or {})
    return ok(item.to_dict())


@bp.delete("/items/<int:item_id>")
@require_roles(*WRITE_ROLES)
def delete_item(item_id):
    item = service.get_item(item_id)
    if item is None:
        return fail("指标不存在", 40410, 404)
    service.delete_item(item)
    return ok(None)
