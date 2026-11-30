from datetime import date, datetime

from ..extensions import db
from ..models.template import FREQUENCIES, ReportTemplate, TemplateItem

DATA_TYPES = ("DECIMAL", "INTEGER", "STRING", "DATE", "BOOLEAN")


class ValidationError(Exception):
    pass


def _parse_date(value):
    if not value:
        return None
    if isinstance(value, date):
        return value
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except (TypeError, ValueError):
        raise ValidationError("日期格式应为 YYYY-MM-DD")


def list_templates(status=None, keyword=None):
    query = ReportTemplate.query
    if status:
        query = query.filter_by(status=status)
    if keyword:
        like = f"%{keyword}%"
        query = query.filter(
            db.or_(ReportTemplate.code.like(like), ReportTemplate.name.like(like))
        )
    return query.order_by(ReportTemplate.code, ReportTemplate.version).all()


def get_template(template_id):
    return db.session.get(ReportTemplate, template_id)


def create_template(data):
    code = (data.get("code") or "").strip()
    name = (data.get("name") or "").strip()
    frequency = data.get("frequency") or "MONTHLY"

    if not code or not name:
        raise ValidationError("模板编码和名称不能为空")
    if frequency not in FREQUENCIES:
        raise ValidationError("不支持的报送频率")

    exists = ReportTemplate.query.filter_by(code=code, version=1).first()
    if exists:
        raise ValidationError("模板编码已存在")

    template = ReportTemplate(
        code=code,
        name=name,
        regulator=(data.get("regulator") or "").strip(),
        frequency=frequency,
        version=1,
        status="DRAFT",
        effective_from=_parse_date(data.get("effective_from")),
    )
    db.session.add(template)
    db.session.commit()
    return template


def update_template(template, data):
    if template.status != "DRAFT":
        raise ValidationError("只有草稿状态的模板可以修改")

    if "name" in data:
        name = (data.get("name") or "").strip()
        if not name:
            raise ValidationError("模板名称不能为空")
        template.name = name
    if "regulator" in data:
        template.regulator = (data.get("regulator") or "").strip()
    if "frequency" in data:
        frequency = data.get("frequency")
        if frequency not in FREQUENCIES:
            raise ValidationError("不支持的报送频率")
        template.frequency = frequency
    if "effective_from" in data:
        template.effective_from = _parse_date(data.get("effective_from"))

    db.session.commit()
    return template


def delete_template(template):
    if template.status != "DRAFT":
        raise ValidationError("只有草稿状态的模板可以删除")
    db.session.delete(template)
    db.session.commit()


def add_item(template, data):
    if template.status != "DRAFT":
        raise ValidationError("只有草稿状态的模板可以维护数据项")

    item_code = (data.get("item_code") or "").strip()
    name = (data.get("name") or "").strip()
    data_type = data.get("data_type") or "DECIMAL"

    if not item_code or not name:
        raise ValidationError("数据项编码和名称不能为空")
    if data_type not in DATA_TYPES:
        raise ValidationError("不支持的数据类型")

    exists = TemplateItem.query.filter_by(
        template_id=template.id, item_code=item_code
    ).first()
    if exists:
        raise ValidationError("数据项编码已存在")

    item = TemplateItem(
        template_id=template.id,
        item_code=item_code,
        name=name,
        data_type=data_type,
        unit=(data.get("unit") or "").strip(),
        required=bool(data.get("required", False)),
        sort_order=int(data.get("sort_order") or 0),
        caliber=data.get("caliber") or "",
        formula=data.get("formula") or "",
        source_table=(data.get("source_table") or "").strip(),
        source_field=(data.get("source_field") or "").strip(),
        source_filter=(data.get("source_filter") or "").strip(),
        effective_from=_parse_date(data.get("effective_from")),
    )
    db.session.add(item)
    db.session.commit()
    return item


def get_item(template, item_id):
    return TemplateItem.query.filter_by(id=item_id, template_id=template.id).first()


def update_item(template, item, data):
    if template.status != "DRAFT":
        raise ValidationError("只有草稿状态的模板可以维护数据项")

    if "item_code" in data:
        item_code = (data.get("item_code") or "").strip()
        if not item_code:
            raise ValidationError("数据项编码不能为空")
        duplicated = TemplateItem.query.filter(
            TemplateItem.template_id == template.id,
            TemplateItem.item_code == item_code,
            TemplateItem.id != item.id,
        ).first()
        if duplicated:
            raise ValidationError("数据项编码已存在")
        item.item_code = item_code
    if "name" in data:
        name = (data.get("name") or "").strip()
        if not name:
            raise ValidationError("数据项名称不能为空")
        item.name = name
    if "data_type" in data:
        if data.get("data_type") not in DATA_TYPES:
            raise ValidationError("不支持的数据类型")
        item.data_type = data.get("data_type")
    if "unit" in data:
        item.unit = (data.get("unit") or "").strip()
    if "required" in data:
        item.required = bool(data.get("required"))
    if "sort_order" in data:
        item.sort_order = int(data.get("sort_order") or 0)
    if "caliber" in data:
        item.caliber = data.get("caliber") or ""
    if "formula" in data:
        item.formula = data.get("formula") or ""
    if "source_table" in data:
        item.source_table = (data.get("source_table") or "").strip()
    if "source_field" in data:
        item.source_field = (data.get("source_field") or "").strip()
    if "source_filter" in data:
        item.source_filter = (data.get("source_filter") or "").strip()
    if "effective_from" in data:
        item.effective_from = _parse_date(data.get("effective_from"))

    db.session.commit()
    return item


def delete_item(item):
    db.session.delete(item)
    db.session.commit()
