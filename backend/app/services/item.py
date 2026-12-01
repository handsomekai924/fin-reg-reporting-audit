from datetime import date, datetime

from ..extensions import db
from ..models.template import DataItem, TemplateItem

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


def list_items(keyword=None):
    query = DataItem.query
    if keyword:
        like = f"%{keyword}%"
        query = query.filter(
            db.or_(DataItem.item_code.like(like), DataItem.name.like(like))
        )
    return query.order_by(DataItem.item_code).all()


def get_item(item_id):
    return db.session.get(DataItem, item_id)


def get_by_code(item_code):
    return DataItem.query.filter_by(item_code=item_code).first()


def create_item(data):
    item_code = (data.get("item_code") or "").strip()
    name = (data.get("name") or "").strip()
    data_type = data.get("data_type") or "DECIMAL"
    if not item_code or not name:
        raise ValidationError("指标编码和名称不能为空")
    if data_type not in DATA_TYPES:
        raise ValidationError("不支持的数据类型")
    if get_by_code(item_code):
        raise ValidationError("指标编码已存在")

    item = DataItem(
        item_code=item_code,
        name=name,
        data_type=data_type,
        unit=(data.get("unit") or "").strip(),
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


def update_item(item, data):
    if "name" in data:
        name = (data.get("name") or "").strip()
        if not name:
            raise ValidationError("指标名称不能为空")
        item.name = name
    if "data_type" in data:
        if data.get("data_type") not in DATA_TYPES:
            raise ValidationError("不支持的数据类型")
        item.data_type = data.get("data_type")
    if "unit" in data:
        item.unit = (data.get("unit") or "").strip()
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

    item.version += 1
    db.session.commit()
    return item


def delete_item(item):
    if TemplateItem.query.filter_by(data_item_id=item.id).first():
        raise ValidationError("指标已被模板引用，不能删除")
    db.session.delete(item)
    db.session.commit()
