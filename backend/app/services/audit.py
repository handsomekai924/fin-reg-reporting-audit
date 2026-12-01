from ..extensions import db
from ..models.audit import AuditLog


def record(
    actor,
    role,
    action,
    object_type="",
    object_id="",
    detail="",
    ip="",
    result="SUCCESS",
):
    log = AuditLog(
        actor=actor or "",
        role=role or "",
        action=action or "",
        object_type=object_type or "",
        object_id=str(object_id or ""),
        result=result or "SUCCESS",
        detail=detail or "",
        ip=ip or "",
    )
    db.session.add(log)
    db.session.commit()
    return log


def list_logs(actor=None, action=None, result=None, limit=200):
    query = AuditLog.query
    if actor:
        query = query.filter_by(actor=actor)
    if action:
        query = query.filter(AuditLog.action.like(f"%{action}%"))
    if result:
        query = query.filter_by(result=result)
    return query.order_by(AuditLog.id.desc()).limit(limit).all()
