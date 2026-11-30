from ..extensions import db
from ..models.report import ExtractBatch, ReportCell, ReportInstance
from ..models.template import ReportingPeriod
from ..services.extract import aggregate_item


class ValidationError(Exception):
    pass


def generate_report(template, period_value, org_code="DEMO001"):
    if template.status != "PUBLISHED":
        raise ValidationError("只有已发布的模板可以生成报表")

    period = ReportingPeriod.query.filter_by(
        template_id=template.id, period_value=period_value
    ).first()
    if period is None:
        raise ValidationError("期次不存在，请先生成期次")

    batch = ExtractBatch(
        template_id=template.id,
        period_value=period_value,
        org_code=org_code,
        status="SUCCESS",
    )
    db.session.add(batch)
    db.session.flush()

    instance = ReportInstance(
        template_id=template.id,
        template_code=template.code,
        template_version=template.version,
        period_value=period_value,
        org_code=org_code,
        status="GENERATED",
    )
    db.session.add(instance)
    db.session.flush()

    for index, item in enumerate(template.items, start=1):
        value = aggregate_item(item, period_value, org_code)
        cell = ReportCell(
            instance_id=instance.id,
            batch_id=batch.id,
            row_no=index,
            item_code=item.item_code,
            item_name=item.name,
            data_type=item.data_type,
            unit=item.unit,
            value=value,
        )
        db.session.add(cell)

    db.session.commit()
    return instance


def list_instances(template_id=None, period_value=None):
    query = ReportInstance.query
    if template_id:
        query = query.filter_by(template_id=template_id)
    if period_value:
        query = query.filter_by(period_value=period_value)
    return query.order_by(ReportInstance.id.desc()).all()


def get_instance(instance_id):
    return db.session.get(ReportInstance, instance_id)
