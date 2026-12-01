import hashlib
import json
import time
from datetime import date, timedelta

from ..extensions import db
from ..models.report import ReportInstance
from ..models.rule import ValidationResult, ValidationRule
from ..models.workflow import ApprovalRecord, Receipt, ReportVersion, Submission
from .validate import create_receipt_task

VERSION_STATUSES = (
    "GENERATED",
    "PENDING_REVIEW",
    "APPROVED",
    "REJECTED",
    "SUBMITTED",
    "ACCEPTED",
    "RETURNED",
)


class ValidationError(Exception):
    pass


def _checksum(snapshot):
    payload = json.dumps(snapshot, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _snapshot(instance):
    return {
        "instance_id": instance.id,
        "template_code": instance.template_code,
        "template_version": instance.template_version,
        "period_value": instance.period_value,
        "org_code": instance.org_code,
        "cells": [
            {
                "item_code": cell.item_code,
                "item_name": cell.item_name,
                "value": str(cell.value) if cell.value is not None else None,
            }
            for cell in instance.cells
        ],
    }


def create_version(instance, created_by):
    latest = (
        ReportVersion.query.filter_by(instance_id=instance.id)
        .order_by(ReportVersion.version_no.desc())
        .first()
    )
    version_no = (latest.version_no if latest else 0) + 1
    snapshot = _snapshot(instance)
    version = ReportVersion(
        instance_id=instance.id,
        version_no=version_no,
        status="GENERATED",
        checksum=_checksum(snapshot),
        snapshot=snapshot,
        created_by=created_by,
    )
    db.session.add(version)
    db.session.commit()
    return version


def list_versions(instance_id):
    return (
        ReportVersion.query.filter_by(instance_id=instance_id)
        .order_by(ReportVersion.version_no.desc())
        .all()
    )


def _require_status(version, *statuses):
    if version.status not in statuses:
        raise ValidationError(f"当前状态 {version.status} 不允许该操作")


def _record(version, node, action, actor, role, comment=""):
    db.session.add(
        ApprovalRecord(
            version_id=version.id,
            node=node,
            action=action,
            actor=actor,
            role=role,
            comment=comment or "",
        )
    )



def _latest_results(instance_id):
    rows = (
        ValidationResult.query.filter_by(instance_id=instance_id)
        .order_by(ValidationResult.id)
        .all()
    )
    latest = {}
    for row in rows:
        latest[row.rule_code] = row
    return list(latest.values())


def assert_validation_ready(instance_id, comment="", require_warning_comment=False):
    enabled_ids = {
        rule.id for rule in ValidationRule.query.filter_by(enabled=True).all()
    }
    results = [
        row for row in _latest_results(instance_id) if row.rule_id in enabled_ids
    ]
    if not results:
        raise ValidationError("请先执行校验后再提交")

    blockers = [
        row
        for row in results
        if row.status == "FAILED" and row.severity in ("BLOCKER", "ERROR")
    ]
    warnings = [
        row for row in results if row.status == "FAILED" and row.severity == "WARNING"
    ]
    if blockers:
        raise ValidationError(f"存在 {len(blockers)} 条未通过的校验规则，禁止提交")
    if warnings and require_warning_comment and not (comment or "").strip():
        raise ValidationError("存在警告项，请填写说明")


def submit_review(version, actor, role, comment=""):
    _require_status(version, "GENERATED", "RETURNED", "REJECTED")
    assert_validation_ready(version.instance_id, comment, require_warning_comment=True)
    version.status = "PENDING_REVIEW"
    _record(version, "SUBMIT", "SUBMIT", actor, role, comment)
    db.session.commit()
    return version


def approve(version, actor, role, comment=""):
    _require_status(version, "PENDING_REVIEW")
    assert_validation_ready(version.instance_id, comment, require_warning_comment=True)
    if actor == version.created_by:
        raise ValidationError("提交人与审批人不能为同一人")
    version.status = "APPROVED"
    _record(version, "APPROVE", "APPROVE", actor, role, comment)
    db.session.commit()
    return version


def reject(version, actor, role, comment=""):
    _require_status(version, "PENDING_REVIEW")
    version.status = "REJECTED"
    _record(version, "APPROVE", "REJECT", actor, role, comment)
    db.session.commit()
    return version


def submit(version, force_result=None):
    _require_status(version, "APPROVED")
    assert_validation_ready(version.instance_id, "", require_warning_comment=False)
    payload = version.snapshot or {}
    submission = Submission(
        version_id=version.id,
        channel="MOCK",
        payload=payload,
    )
    db.session.add(submission)
    db.session.flush()

    result = "ACCEPTED"
    code = "0000"
    message = "受理成功"
    if force_result == "RETURNED":
        result = "RETURNED"
        code = "E1023"
        message = "数据项与上期差异过大，请核实后重新报送"

    receipt = Receipt(
        submission_id=submission.id,
        receipt_no=f"RC{version.id:06d}{int(time.time()) % 100000:05d}",
        result=result,
        code=code,
        message=message,
    )
    db.session.add(receipt)
    db.session.flush()

    version.status = result
    db.session.commit()

    task = None
    if result == "RETURNED":
        task = create_receipt_task(
            version.instance_id,
            receipt.id,
            version.created_by,
            (date.today() + timedelta(days=7)).isoformat(),
            message,
        )
    return submission, receipt, task


def list_submissions():
    return Submission.query.order_by(Submission.id.desc()).all()


def list_receipts():
    return Receipt.query.order_by(Receipt.id.desc()).all()


def approval_records(version_id):
    return (
        ApprovalRecord.query.filter_by(version_id=version_id)
        .order_by(ApprovalRecord.id)
        .all()
    )
