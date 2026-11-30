import calendar
from datetime import date, datetime, timedelta

from ..extensions import db
from ..models.template import FREQUENCIES, ReportTemplate, ReportingPeriod, TemplateItem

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


def publish_template(template):
    if template.status != "DRAFT":
        raise ValidationError("只有草稿状态的模板可以发布")
    if not template.items:
        raise ValidationError("发布前至少需要一个数据项")

    if template.effective_from is None:
        template.effective_from = date.today()

    published = ReportTemplate.query.filter(
        ReportTemplate.code == template.code,
        ReportTemplate.id != template.id,
        ReportTemplate.status == "PUBLISHED",
    ).all()
    for other in published:
        other.status = "DEPRECATED"

    template.status = "PUBLISHED"
    for item in template.items:
        if item.effective_from is None:
            item.effective_from = template.effective_from

    db.session.commit()
    return template


def clone_template(template):
    if template.status != "PUBLISHED":
        raise ValidationError("只有已发布的模板可以升版")

    latest = (
        ReportTemplate.query.filter_by(code=template.code)
        .order_by(ReportTemplate.version.desc())
        .first()
    )
    version = (latest.version if latest else template.version) + 1

    cloned = ReportTemplate(
        code=template.code,
        name=template.name,
        regulator=template.regulator,
        frequency=template.frequency,
        version=version,
        status="DRAFT",
        effective_from=None,
    )
    db.session.add(cloned)
    db.session.flush()

    for item in template.items:
        cloned.items.append(
            TemplateItem(
                item_code=item.item_code,
                name=item.name,
                data_type=item.data_type,
                unit=item.unit,
                required=item.required,
                sort_order=item.sort_order,
                caliber=item.caliber,
                formula=item.formula,
                source_table=item.source_table,
                source_field=item.source_field,
                source_filter=item.source_filter,
                effective_from=None,
            )
        )

    db.session.commit()
    return cloned


def _month_end(year, month):
    return date(year, month, calendar.monthrange(year, month)[1])


def _adjust_deadline(day):
    while day.weekday() >= 5:
        day += timedelta(days=1)
    return day


def _period_definitions(frequency, year):
    definitions = []
    if frequency == "MONTHLY":
        for month in range(1, 13):
            definitions.append(
                (f"{year}-{month:02d}", date(year, month, 1), _month_end(year, month))
            )
    elif frequency == "QUARTERLY":
        for quarter in range(1, 5):
            definitions.append(
                (
                    f"{year}-Q{quarter}",
                    date(year, quarter * 3 - 2, 1),
                    _month_end(year, quarter * 3),
                )
            )
    elif frequency == "SEMIANNUAL":
        for half in range(1, 3):
            definitions.append(
                (
                    f"{year}-H{half}",
                    date(year, half * 6 - 5, 1),
                    _month_end(year, half * 6),
                )
            )
    else:
        definitions.append((f"{year}", date(year, 1, 1), date(year, 12, 31)))
    return definitions


def generate_periods(template, year):
    if template.status != "PUBLISHED":
        raise ValidationError("只有已发布的模板可以生成期次")
    if not isinstance(year, int) or year < 2000 or year > 2100:
        raise ValidationError("年份应在 2000 到 2100 之间")

    existing = {
        period.period_value
        for period in ReportingPeriod.query.filter_by(template_id=template.id).all()
    }

    created = 0
    skipped = 0
    for value, start, end in _period_definitions(template.frequency, year):
        if value in existing:
            skipped += 1
            continue
        deadline = _adjust_deadline(end + timedelta(days=15))
        db.session.add(
            ReportingPeriod(
                template_id=template.id,
                period_type=template.frequency,
                period_value=value,
                start_date=start,
                end_date=end,
                deadline=deadline,
            )
        )
        created += 1

    db.session.commit()
    return created, skipped


def list_periods(template_id=None, year=None):
    query = ReportingPeriod.query
    if template_id:
        query = query.filter_by(template_id=template_id)
    if year:
        query = query.filter(ReportingPeriod.period_value.like(f"{year}%"))
    return query.order_by(ReportingPeriod.period_value).all()
