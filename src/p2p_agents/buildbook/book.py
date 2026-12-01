"""Read and write the Process Director build book (.xlsx).

Layout (as in the Unify build template):
- an index sheet ("Build Details  (2)") with one row per object: Sl No, WP Details, module, IMG object,
  description, transaction, Object Sheet No (T101/M101...), Activity (Transportable / Manual Activity),
  Build Document status, System configuration Status, Start/End date, Change Owner, Transport No,
  Task No, Comments, Effort;
- one sheet per object: row 2 = IMG object | title | transaction, row 4 = column headers, row 5+ = entries;
- "Transport Details ", "Revision History" and "Version" sheets.

Writing never touches the source file: a filled copy is saved next to the run.
"""

from __future__ import annotations

import copy
import re
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Any

import openpyxl
from openpyxl.worksheet.worksheet import Worksheet

INDEX_HINT = "WP Details"  # the index sheet is the one whose header row has this column
HEADER_ROW, FIRST_ROW = 4, 5

# Columns of the index sheet, matched by (normalised) header text
INDEX_COLUMNS = {
    "sl": "sl no", "wp": "wp details", "module": "readsoft module", "img": "img object", "description": "discription",
    "tcode": "transaction code", "sheet": "object sheet no", "activity": "activity", "doc_status": "build document status",
    "sys_status": "system configuration status", "start": "start date", "end": "end date", "owner": "change owner",
    "transport": "transport no", "task": "task no", "comments": "comments", "effort": "effort required in hours",
}


def _norm(value: Any) -> str:
    return re.sub(r"\s+", " ", str(value or "")).strip().lower()


def _text(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value).strip()


@dataclass
class BookObject:
    """One row of the index: a customizing object (T...), a job (M...) or a manual ReadSoft item."""
    row: int
    sl: str
    wp: str
    module: str
    img: str
    description: str
    tcode: str
    sheet: str
    activity: str
    doc_status: str
    sys_status: str
    comments: str
    effort: float | None

    @property
    def in_scope(self) -> bool:
        return _norm(self.doc_status) != "not required"

    @property
    def kind(self) -> str:
        """transport: SAP customizing written through a transport; job: SM36 background job; manual: outside SAP."""
        if self.sheet.upper().startswith("T") and _norm(self.activity) == "transportable":
            return "transport"
        if self.sheet.upper().startswith("M") or _norm(self.tcode) == "sm36":
            return "job"
        return "manual"

    @property
    def key(self) -> str:
        return self.sheet or f"row{self.row}"


@dataclass
class ObjectTable:
    """The entries of one object sheet (T101...)."""
    sheet: str
    img: str
    title: str
    columns: list[str]
    rows: list[dict[str, str]] = field(default_factory=list)

    @property
    def company_code_column(self) -> str | None:
        for c in self.columns:
            if _norm(c) in ("company code", "cocd", "compan code", "company code (2)"):
                return c
        return None


@dataclass
class Book:
    path: Path
    index_sheet: str
    objects: list[BookObject]
    tables: dict[str, ObjectTable]

    def object(self, sheet: str) -> BookObject:
        for o in self.objects:
            if o.sheet == sheet:
                return o
        raise KeyError(f"no object {sheet} in the build book")

    def summary(self) -> dict[str, Any]:
        by_kind: dict[str, int] = {}
        for o in self.objects:
            if o.in_scope:
                by_kind[o.kind] = by_kind.get(o.kind, 0) + 1
        return {"objects": len(self.objects), "in_scope": sum(o.in_scope for o in self.objects),
                "not_required": sum(not o.in_scope for o in self.objects), "by_kind": by_kind,
                "tables": len(self.tables), "entries": sum(len(t.rows) for t in self.tables.values())}


def _index_sheet(wb) -> Worksheet:
    for ws in wb.worksheets:
        header = [_norm(c.value) for c in next(ws.iter_rows(min_row=1, max_row=1))]
        if _norm(INDEX_HINT) in header:
            return ws
    raise ValueError("no index sheet with a 'WP Details' column found")


def _unique(headers: list[str]) -> list[str]:
    seen: dict[str, int] = {}
    out = []
    for h in headers:
        n = seen.get(h, 0) + 1
        seen[h] = n
        out.append(h if n == 1 else f"{h} ({n})")
    return out


def _read_table(ws: Worksheet) -> ObjectTable | None:
    row2 = [_text(c.value) for c in next(ws.iter_rows(min_row=2, max_row=2), ())]
    header_cells = list(next(ws.iter_rows(min_row=HEADER_ROW, max_row=HEADER_ROW), ()))
    while header_cells and header_cells[-1].value in (None, ""):
        header_cells.pop()
    if not header_cells:
        return None
    columns = _unique([_text(c.value) or f"Column {i + 1}" for i, c in enumerate(header_cells)])
    rows, empty = [], 0
    for values in ws.iter_rows(min_row=FIRST_ROW, max_col=len(columns), values_only=True):
        cells = [_text(v) for v in values]
        if not any(cells):
            empty += 1
            if empty >= 20:  # some sheets declare a million rows; stop at the real data
                break
            continue
        empty = 0
        rows.append(dict(zip(columns, cells)))
    return ObjectTable(sheet=ws.title, img=row2[0] if row2 else "", title=row2[1] if len(row2) > 1 else "",
                       columns=columns, rows=rows)


def load_book(path: str | Path) -> Book:
    path = Path(path)
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    try:
        index = _index_sheet(wb)
        header = [_norm(c.value) for c in next(index.iter_rows(min_row=1, max_row=1))]
        col = {k: header.index(v) for k, v in INDEX_COLUMNS.items() if v in header}
        objects = []
        for r, values in enumerate(index.iter_rows(min_row=2, values_only=True), start=2):
            values = list(values)
            get = lambda k: _text(values[col[k]]) if k in col and col[k] < len(values) else ""  # noqa: E731
            if not get("description") and not get("img"):
                continue
            effort = get("effort")
            objects.append(BookObject(
                row=r, sl=get("sl"), wp=get("wp"), module=get("module"), img=get("img"), description=get("description"),
                tcode=get("tcode"), sheet=get("sheet"), activity=get("activity"), doc_status=get("doc_status"),
                sys_status=get("sys_status"), comments=get("comments"),
                effort=float(effort) if re.fullmatch(r"\d+(\.\d+)?", effort) else None))
        tables = {}
        names = set(wb.sheetnames)
        for o in objects:
            if o.kind == "transport" and o.sheet in names:
                table = _read_table(wb[o.sheet])
                if table:
                    tables[o.sheet] = table
        return Book(path=path, index_sheet=index.title, objects=objects, tables=tables)
    finally:
        wb.close()


# ───────────────────────────── writing ─────────────────────────────

@dataclass
class ObjectResult:
    """What happened to one object; written into its index row."""
    sheet: str
    doc_status: str = ""        # Build Document status
    sys_status: str = ""        # System configuration Status
    start: date | None = None
    end: date | None = None
    owner: str = ""
    transport: str = ""
    task: str = ""
    comments: str = ""
    rows: list[dict[str, str]] | None = None  # entries to write into the object sheet (as-built)


def _write_rows(ws: Worksheet, columns: list[str], rows: list[dict[str, str]]) -> None:
    """Replace the entries below the header, keeping the first entry row's formatting."""
    template = [copy.copy(ws.cell(FIRST_ROW, c + 1)._style) for c in range(len(columns))]
    last = max(FIRST_ROW, min(ws.max_row, FIRST_ROW + 5000))
    for r in range(FIRST_ROW, last + 1):
        for c in range(1, len(columns) + 1):
            ws.cell(r, c).value = None
    for i, row in enumerate(rows):
        for c, name in enumerate(columns):
            cell = ws.cell(FIRST_ROW + i, c + 1)
            cell.value = row.get(name) or None
            cell._style = copy.copy(template[c])


def write_book(book: Book, out: str | Path, results: dict[str, ObjectResult], *, transports: list[dict[str, str]],
               revision: dict[str, str] | None = None) -> Path:
    """Save a filled copy of the build book: index statuses, object sheets, transports, revision history."""
    out = Path(out)
    wb = openpyxl.load_workbook(book.path)
    index = wb[book.index_sheet]
    header = [_norm(c.value) for c in index[1]]
    col = {k: header.index(v) + 1 for k, v in INDEX_COLUMNS.items() if v in header}
    for o in book.objects:
        res = results.get(o.key)
        if not res:
            continue
        for key, value in (("doc_status", res.doc_status), ("sys_status", res.sys_status), ("start", res.start),
                           ("end", res.end), ("owner", res.owner), ("transport", res.transport), ("task", res.task),
                           ("comments", res.comments)):
            if value and key in col:
                index.cell(o.row, col[key]).value = value
        if res.rows is not None and o.sheet in wb.sheetnames and o.sheet in book.tables:
            _write_rows(wb[o.sheet], book.tables[o.sheet].columns, res.rows)

    # the older index sheet ("Build Details "), if present, gets the same status/transport
    for ws in wb.worksheets:
        if ws.title == book.index_sheet:
            continue
        head = [_norm(c.value) for c in ws[1]]
        if "object sheet no" in head and "status" in head:
            c_sheet, c_status = head.index("object sheet no") + 1, head.index("status") + 1
            c_tr = head.index("transport no") + 1 if "transport no" in head else None
            c_owner = head.index("change owner") + 1 if "change owner" in head else None
            for r in range(2, ws.max_row + 1):
                res = results.get(_text(ws.cell(r, c_sheet).value))
                if res and res.sys_status:
                    ws.cell(r, c_status).value = {"Completed": "Complete"}.get(res.sys_status, res.sys_status)
                    if c_tr and res.transport:
                        ws.cell(r, c_tr).value = res.transport
                    if c_owner and res.owner:
                        ws.cell(r, c_owner).value = res.owner

    for name in wb.sheetnames:
        if _norm(name) == "transport details" and transports:
            ws = wb[name]
            for i, t in enumerate(transports, start=2):
                ws.cell(i, 1).value = i - 1
                ws.cell(i, 2).value = t.get("transport")
                ws.cell(i, 3).value = t.get("description")
                ws.cell(i, 4).value = t.get("type")
        if _norm(name) in ("revision history", "version") and revision:
            ws = wb[name]
            last = max((r for r in range(1, ws.max_row + 1) if any(ws.cell(r, c).value not in (None, "") for c in (1, 2, 3))),
                       default=1)
            # a template row with only a number in column A (e.g. "1" and nothing else) is filled in, not skipped
            r = last if last > 1 and not any(ws.cell(last, c).value for c in (2, 3)) else last + 1
            values = ((revision.get("version"), revision.get("reference"), revision.get("reason"))
                      if _norm(name) == "revision history" else (revision.get("version"), revision.get("reason")))
            for c, v in enumerate(values, start=1):
                ws.cell(r, c).value = v
    out.parent.mkdir(parents=True, exist_ok=True)
    wb.save(out)
    return out
