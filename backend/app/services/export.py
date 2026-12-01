from decimal import Decimal
from io import BytesIO
from zipfile import ZIP_DEFLATED, ZipFile

from ..extensions import db
from ..models.business import (
    DepositRecord,
    InterbankRecord,
    LoanClassification,
    LoanRecord,
    OffBalanceItem,
)
from ..models.report import ReportCell, ReportInstance
from ..models.template import TemplateItem

SOURCE_MODELS = {
    "loan_record": (LoanRecord, LoanRecord.balance, "balance"),
    "loan_classification": (LoanClassification, LoanClassification.balance, "balance"),
    "deposit_record": (DepositRecord, DepositRecord.balance, "balance"),
    "interbank_record": (InterbankRecord, InterbankRecord.balance, "balance"),
    "off_balance_item": (OffBalanceItem, OffBalanceItem.amount, "amount"),
}


def provenance(instance_id, item_code):
    instance = db.session.get(ReportInstance, instance_id)
    if instance is None:
        return None
    cell = ReportCell.query.filter_by(
        instance_id=instance_id, item_code=item_code
    ).first()
    if cell is None:
        return None
    item = TemplateItem.query.filter_by(
        template_id=instance.template_id, item_code=item_code
    ).first()

    sources = []
    transform = ""
    if item and item.source_table in SOURCE_MODELS:
        model, column, field = SOURCE_MODELS[item.source_table]
        query = model.query.filter_by(
            period=instance.period_value, org_code=instance.org_code
        )
        if item.source_table == "loan_record":
            query = query.filter(LoanRecord.status != "WRITTEN_OFF")
        if item.source_table == "loan_classification" and item.source_filter.startswith(
            "category="
        ):
            query = query.filter(
                LoanClassification.category == item.source_filter.split("=", 1)[1]
            )
        rows = query.limit(50).all()
        for row in rows:
            sources.append(
                {
                    "table": item.source_table,
                    "pk": row.id,
                    "field": field,
                    "value": str(getattr(row, field)),
                }
            )
        transform = (
            f"SUM({field}) WHERE period='{instance.period_value}' "
            f"AND org_code='{instance.org_code}'"
        )

    return {
        "instance_id": instance_id,
        "item_code": item_code,
        "item_name": cell.item_name,
        "value": str(cell.value) if cell.value is not None else None,
        "batch_id": cell.batch_id,
        "source_table": item.source_table if item else "",
        "transform": transform,
        "sources": sources,
    }


def _column_letter(index):
    letters = ""
    while index > 0:
        index, remainder = divmod(index - 1, 26)
        letters = chr(65 + remainder) + letters
    return letters


def _escape(text):
    return (
        str(text)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )


def _cell(ref, value):
    if isinstance(value, (int, float, Decimal)):
        return f'<c r="{ref}"><v>{value}</v></c>'
    return f'<c r="{ref}" t="inlineStr"><is><t>{_escape(value)}</t></is></c>'


def build_workbook(title, headers, rows):
    sheet_rows = []
    header_cells = "".join(
        _cell(f"{_column_letter(index + 1)}1", header)
        for index, header in enumerate(headers)
    )
    sheet_rows.append(f'<row r="1">{header_cells}</row>')
    for row_index, row in enumerate(rows, start=2):
        cells = "".join(
            _cell(f"{_column_letter(index + 1)}{row_index}", value)
            for index, value in enumerate(row)
        )
        sheet_rows.append(f'<row r="{row_index}">{cells}</row>')

    sheet = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        f"<sheetData>{''.join(sheet_rows)}</sheetData></worksheet>"
    )

    workbook = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
        f'<sheets><sheet name="{_escape(title)[:31]}" sheetId="1" r:id="rId1"/></sheets>'
        "</workbook>"
    )

    content_types = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
        '<Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
        "</Types>"
    )

    rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>'
        "</Relationships>"
    )

    workbook_rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/>'
        "</Relationships>"
    )

    buffer = BytesIO()
    with ZipFile(buffer, "w", ZIP_DEFLATED) as archive:
        archive.writestr("[Content_Types].xml", content_types)
        archive.writestr("_rels/.rels", rels)
        archive.writestr("xl/workbook.xml", workbook)
        archive.writestr("xl/_rels/workbook.xml.rels", workbook_rels)
        archive.writestr("xl/worksheets/sheet1.xml", sheet)
    buffer.seek(0)
    return buffer
