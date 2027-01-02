"""Russian operations workbook. Only export controlled labels, counts and row numbers."""

from __future__ import annotations

from decimal import Decimal
from io import BytesIO
from typing import Any

from openpyxl import Workbook
from openpyxl.cell import WriteOnlyCell
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

MIME = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
DETAIL_LIMIT = 20_000

# Never pass through message, column, sheet, file, identifier or value strings.
_ACTIONS = {
    "empty_sku": "Заполните артикул",
    "duplicate_sku": "Проверьте повтор артикула",
    "duplicate_barcode": "Сверьте штрихкод с другими товарами",
    "invalid_price": "Исправьте формат цены",
    "negative_price": "Проверьте отрицательную цену",
    "invalid_stock": "Исправьте формат остатка",
    "negative_stock": "Проверьте отрицательный остаток",
    "fractional_stock": "Уточните единицу измерения и дробный остаток",
    "ambiguous_numeric_format": "Уточните разделители разрядов и дробной части",
    "missing_required_value": "Заполните обязательное поле",
    "missing_required_column": "Добавьте обязательный столбец",
    "invalid_allowed_value": "Сверьте значение со справочником",
    "missing_category_value": "Укажите категорию",
    "missing_category_required_value": "Заполните характеристику категории",
    "missing_category_required_column": "Добавьте столбец характеристики категории",
    "missing_category_column": "Укажите столбец категории",
    "missing_allowed_values_column": "Проверьте столбец для сверки со справочником",
    "missing_sku_column": "Укажите столбец артикулов",
    "missing_gtin_column": "Укажите столбец штрихкодов",
    "missing_column": "Проверьте сопоставление столбцов",
    "invalid_gtin_checksum": "Проверьте контрольную цифру GTIN",
    "unrecognized_gtin_format": "Проверьте формат GTIN",
    "row_column_count_mismatch": "Сверьте число полей с заголовком",
    "empty_header": "Добавьте строку заголовков",
    "empty_header_name": "Заполните название столбца",
    "duplicate_header": "Устраните повтор названия столбца",
    "ambiguous_semantic_header": "Уточните назначение похожих столбцов",
    "price_became_zero": "Подтвердите обнуление цены",
    "large_price_drop": "Проверьте резкое снижение цены",
    "stock_zeroed": "Подтвердите обнуление остатка",
    "large_stock_drop": "Сверьте резкое снижение остатка",
    "barcode_changed": "Подтвердите замену штрихкода",
    "barcode_removed": "Проверьте удаление штрихкода",
    "barcode_added": "Сверьте новый штрихкод",
    "product_name_cleared": "Восстановите или подтвердите удаление названия",
    "mass_product_removal": "Проверьте фильтры выгрузки и массовое удаление",
    "price_column_removed": "Проверьте исчезновение столбца цен",
    "stock_column_removed": "Проверьте исчезновение столбца остатков",
}


_FILLS = {color: PatternFill("solid", fgColor=color)
          for color in ("17345A", "EBF3FA", "FFFFFF", "FDEBE9", "FFF3D5", "DCF5EE")}
_HEADER = Font(name="Calibri", size=12, bold=True, color="FFFFFF")
_BODY = Font(name="Calibri", size=11, color="17345A")
_BOLD = Font(name="Calibri", size=11, bold=True, color="17345A")
_ALIGN = Alignment(vertical="center", wrap_text=True, indent=1)


def _line(sheet, values, *, header=False):
    color = "EBF3FA" if sheet._flux_rows % 2 else "FFFFFF"
    if header:
        color = "17345A"
    elif values[0] == "Ошибка" or (values[0] == "Ошибки" and values[1]):
        color = "FDEBE9"
    elif values[0] in ("Сигнал сравнения", "Проверить") or (
        values[0] == "Предупреждения" and values[1]
    ):
        color = "FFF3D5"
    elif values[0] in ("Ошибки", "Предупреждения"):
        color = "DCF5EE"
    sheet._flux_rows += 1
    height = 32 if header else 30
    if sheet.title == "Изменения" and len(values[-1]) > 70:
        height = 68
    sheet.row_dimensions[sheet._flux_rows].height = height
    cells = []
    for index, value in enumerate(values):
        cell = WriteOnlyCell(sheet, value=value)
        cell.fill = _FILLS[color]
        cell.font = _HEADER if header else _BOLD if index == 0 else _BODY
        cell.alignment = _ALIGN
        if isinstance(value, Decimal):
            cell.number_format = '#,##0.00 "₽"'
            cell.font = _BOLD
        cells.append(cell)
    sheet.append(cells)


def _sheet(book, name, headers, widths):
    sheet = book.create_sheet(name)
    sheet._flux_rows = 0
    sheet.sheet_properties.pageSetUpPr.fitToPage = True
    sheet.page_setup.orientation = "landscape"
    sheet.page_setup.fitToWidth = 1
    sheet.page_setup.fitToHeight = 0
    sheet.print_title_rows = "1:1"
    sheet.freeze_panes = "A2"
    sheet.sheet_view.showGridLines = False
    sheet.sheet_properties.tabColor = "167966"
    for index, width in enumerate(widths, 1):
        sheet.column_dimensions[get_column_letter(index)].width = width
    _line(sheet, headers, header=True)
    return sheet


def _revenue_sheet(book, detail):
    sheet = _sheet(book, "Выручка", ("Продано от остатка", "Разница, ₽", "Сценарий"),
                   (34, 36, 75))
    amounts = detail["amounts_rub"]
    if amounts:
        for share in ("100", "75", "50", "25"):
            amount = amounts[share]
            # Excel supports 15 significant digits. Keep larger amounts exact as text.
            display = Decimal(amount) if len(amount.replace(".", "")) <= 15 else amount
            _line(sheet, (share + "%", display, "При одинаковом объёме продаж по обеим ценам"))
    else:
        reason = "Нужны две цены и новый остаток в разных столбцах"
        if detail["columns_ready"]:
            reason = "Нет сопоставленных строк с подходящими ценами и остатком"
        _line(sheet, ("Нет оценки", None, reason))
    _line(sheet, ("Совпало позиций", detail["matched"], "По уникальным артикулам в обеих выгрузках"))
    _line(sheet, ("Пригодно для расчёта", detail["eligible"], "Цены в рублях и остаток в целых единицах"))
    _line(sheet, ("Снижений с остатком", detail["reductions"], "Все снижения, включая обнуления цены"))
    _line(sheet, ("Метод", None, "Разница цен × новый остаток × доля продаж. Рост цен не учитывается."))
    _line(sheet, ("Ограничения", None, "Это сценарий выручки. Спрос, затраты и прибыль не оцениваются."))


def render_workbook(report: dict[str, Any]) -> bytes:
    """Accept only server-produced audit/compare results, never client JSON."""
    if report["mode"] not in ("audit", "comparison"):
        raise ValueError("Excel export requires a catalog audit or comparison.")
    compare = report["mode"] == "comparison"
    data, totals = report["payload"], report["summary"]
    book = Workbook(write_only=True)
    summary = _sheet(book, "Сводка", ("FLUXUS LIMA", "Количество", "Что проверить"), (38, 18, 72))
    if report.get("demo"):
        _line(summary, ("ДЕМО", None, "Пример на вымышленных данных"))
    if compare and "revenue" in report:
        detail = report["revenue"]
        _revenue_sheet(book, detail)
        _line(summary, ("Расчёт выручки", None, "Сценарии продажи от 25 до 100% остатка на листе «Выручка»"))
    if compare:
        for key, label, note in (
            ("baseline_rows", "Старая выгрузка", "Строк до обновления"),
            ("candidate_rows", "Новая выгрузка", "Строк после обновления"),
            ("added", "Добавлено", "Подтвердите расширение ассортимента"),
            ("removed", "Исчезло", "Сверьте фильтры и список снятых с продажи товаров"),
            ("updated", "Изменено", "Проверьте лист «Изменения»"),
            ("unchanged", "Без изменений", "Совпавшие позиции без изменений"),
            ("ambiguous_baseline_skus", "Повторы в старой выгрузке", "Группы артикулов вне сравнения"),
            ("ambiguous_candidate_skus", "Повторы в новой выгрузке", "Группы артикулов вне сравнения"),
            ("baseline_blank_sku_rows", "Без артикула в старой", "Строки вне сравнения"),
        ):
            _line(summary, (label, totals[key], note))
    else:
        _line(summary, ("Проверено строк", data["rows_checked"], "Один каталог"))
    quality = report.get("quality")
    if quality:
        score = quality["score"]
        if score is None:
            reason = "Нет строк данных" if quality["reason"] == "empty" else "Проверьте заголовки и правила"
            _line(summary, ("Качество каталога", "Нет оценки", reason))
        else:
            scope = "Новая выгрузка" if compare else "Каталог"
            detail = f"{scope}. Без замечаний {quality['clean']} из {quality['rows']} строк"
            _line(summary, ("Качество из 100", score, detail))
    next_step = "Исправьте ошибки и повторите проверку" if totals["errors"] else "Ошибок по правилам нет"
    _line(summary, ("Ошибки", totals["errors"], next_step))
    _line(summary, ("Предупреждения", totals["warnings"], "Срабатывания правил, а не число товаров"))
    _line(summary, ("Конфиденциальность", None, "Артикулы, значения и названия файлов исключены"))
    _line(summary, ("Ограничения", None, "Отчёт не гарантирует приёмку файла площадкой"))
    if compare:
        for key, count in data["review_flags"].items():
            _line(summary, ("Сигнал сравнения", count, _ACTIONS.get(key, "Сверьте выгрузки")))

    issues = _sheet(book, "Проверка", ("Приоритет", "Источник", "Строка", "Действие", "Код"),
                    (23, 22, 14, 60, 44))
    count = 0
    for issue in report["issues"]:
        if "affected" in issue:  # Aggregate signals are already in the summary.
            continue
        count += 1
        if count <= DETAIL_LIMIT:
            source = "Старая" if issue.get("source") == "baseline" else "Новая"
            code = issue["code"]
            _line(issues, ("Ошибка" if issue["severity"] == "error" else "Проверить",
                           source if compare else "Каталог", issue.get("row"),
                           _ACTIONS.get(code, "См. подробности в приложении"),
                           code if code in _ACTIONS else "other"))
    _finish(issues, summary, count, 5)

    if compare:
        changes = _sheet(book, "Изменения",
                         ("Изменение", "Строка до", "Строка после", "Сигналы по товару"),
                         (24, 18, 18, 86))
        count = 0
        for key, label in (("updated_products", "Изменён"), ("removed_products", "Исчез"),
                           ("added_products", "Добавлен")):
            for item in data[key]:
                count += 1
                if count <= DETAIL_LIMIT:
                    signals = [_ACTIONS.get(flag, "Сверьте товар") for flag in item["flags"]]
                    _line(changes, (label, item["baseline_row"], item["candidate_row"],
                                    " • ".join(signals) or "Без сигналов"))
        _finish(changes, summary, count, 4)
    output = BytesIO()
    book.save(output)
    return output.getvalue()


def _finish(sheet, summary, count, columns):
    shown = min(count, DETAIL_LIMIT)
    if shown:
        sheet.auto_filter.ref = f"A1:{get_column_letter(columns)}{shown + 1}"
    note = "Все записи показаны" if shown == count else f"Только первые {shown}. Полный список в JSON"
    _line(summary, (f"Лист «{sheet.title}»", count, note))
