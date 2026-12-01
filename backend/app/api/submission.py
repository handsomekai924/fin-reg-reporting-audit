from flask import Blueprint, request

from . import current_identity, fail, ok, require_roles
from ..extensions import db
from ..models.report import ReportInstance
from ..models.workflow import Receipt, ReportVersion, Submission
from ..services import workflow as service
from ..services.workflow import ValidationError

bp = Blueprint("workflow", __name__)

READ_ROLES = ("reporter", "admin", "reviewer", "approver", "auditor")
WRITE_ROLES = ("reporter", "admin")
APPROVE_ROLES = ("reviewer", "approver", "admin")


@bp.errorhandler(ValidationError)
def handle_validation_error(error):
    return fail(str(error), 40008, 400)


def _payload():
    return request.get_json(silent=True) or {}


def _actor():
    role, username = current_identity()
    return username or role or ""


def _role():
    role, _ = current_identity()
    return role or ""


@bp.post("/reports/<int:instance_id>/versions")
@require_roles(*WRITE_ROLES)
def create_version(instance_id):
    instance = db.session.get(ReportInstance, instance_id)
    if instance is None:
        return fail("报表不存在", 40404, 404)
    version = service.create_version(instance, _actor())
    return ok(version.to_dict(), "created")


@bp.get("/reports/<int:instance_id>/versions")
@require_roles(*READ_ROLES)
def list_versions(instance_id):
    versions = service.list_versions(instance_id)
    return ok([version.to_dict() for version in versions])


@bp.get("/versions/<int:version_id>")
@require_roles(*READ_ROLES)
def get_version(version_id):
    version = db.session.get(ReportVersion, version_id)
    if version is None:
        return fail("版本不存在", 40408, 404)
    data = version.to_dict()
    data["approvals"] = [
        record.to_dict() for record in service.approval_records(version.id)
    ]
    return ok(data)


@bp.post("/versions/<int:version_id>/review")
@require_roles(*WRITE_ROLES)
def submit_review(version_id):
    version = db.session.get(ReportVersion, version_id)
    if version is None:
        return fail("版本不存在", 40408, 404)
    version = service.submit_review(
        version, _actor(), _role(), _payload().get("comment", "")
    )
    return ok(version.to_dict())


@bp.post("/versions/<int:version_id>/approve")
@require_roles(*APPROVE_ROLES)
def approve(version_id):
    version = db.session.get(ReportVersion, version_id)
    if version is None:
        return fail("版本不存在", 40408, 404)
    version = service.approve(version, _actor(), _role(), _payload().get("comment", ""))
    return ok(version.to_dict())


@bp.post("/versions/<int:version_id>/reject")
@require_roles(*APPROVE_ROLES)
def reject(version_id):
    version = db.session.get(ReportVersion, version_id)
    if version is None:
        return fail("版本不存在", 40408, 404)
    version = service.reject(version, _actor(), _role(), _payload().get("comment", ""))
    return ok(version.to_dict())


@bp.post("/submissions")
@require_roles(*WRITE_ROLES)
def submit():
    version = db.session.get(ReportVersion, _payload().get("version_id"))
    if version is None:
        return fail("版本不存在", 40408, 404)
    submission, receipt, task = service.submit(
        version, _payload().get("force_result")
    )
    data = {"submission": submission.to_dict(), "receipt": receipt.to_dict()}
    if task is not None:
        data["task"] = task.to_dict()
    return ok(data, "created")


@bp.get("/submissions")
@require_roles(*READ_ROLES)
def list_submissions():
    return ok([submission.to_dict() for submission in service.list_submissions()])


@bp.get("/receipts")
@require_roles(*READ_ROLES)
def list_receipts():
    return ok([receipt.to_dict() for receipt in service.list_receipts()])
