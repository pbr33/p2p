"""Read, generate and write the cutover runbook workbook (MTP plan, post go-live, APS/KTA plans, access, checklist).

Sheets are found by header text, not position, so a re-ordered or renamed copy still works.
"""

from __future__ import annotations

import csv
import re
import tomllib
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any

import openpyxl

# sheet role -> (header that identifies it, activity, owner, status, comments, due, start)
ROLES = {
    "plan":      ("Release Activity Description", "Release Activity Description", "Owner", "Status", "Comments/Notes", "ETA to Complete", "Target Start Date"),
    "postlive":  ("Post Go-Live / Hypercare Activity", "Post Go-Live / Hypercare Activity", "Owner", "Status", "Comments / Exit Criteria", "", ""),
    "aps":       ("APS Activities Coupa production cutover", "APS Activities Coupa production cutover", "Resource Name", "Status", "comments", "Action Date", "Action Date"),
    "kta":       ("KTA activities for HU01 Hungary Prod cutover", "KTA activities for HU01 Hungary Prod cutover", "Resource Name", "Status", "comments", "Action Date", "Action Date"),
    "checklist": ("Checklist", "Checklist", "", "Status", "Comments", "", ""),
    "access":    ("SESA", "Name", "", "", "", "", ""),
}
DONE = {"completed", "n/a"}


def _s(v: Any) -> str:
    if v is None:
        return ""
    if isinstance(v, datetime):
        return v.strftime("%d-%b-%Y")
    return str(v).strip()


@dataclass
class Activity:
    sheet: str
    role: str
    row: int
    text: str
    owner: str
    status: str
    due: date | None
    start: date | None = None
    fields: dict[str, str] = field(default_factory=dict)

    @property
    def done(self) -> bool:
        return self.status.strip().lower() in DONE


@dataclass
class Runbook:
    path: Path
    activities: list[Activity]
    users: list[dict[str, str]]
    columns: dict[str, dict[str, int]]  # sheet -> header -> column number

    def by_role(self, role: str) -> list[Activity]:
        return [a for a in self.activities if a.role == role]


def _role(headers: list[str]) -> str | None:
    for role, (marker, *_rest) in ROLES.items():
        if any(h == marker or (role == "kta" and h.lower().startswith("kta activities")) for h in headers):
            return role
    return None


def load_runbook(path: str | Path) -> Runbook:
    path = Path(path)
    wb = openpyxl.load_workbook(path, data_only=True)
    activities, users, columns = [], [], {}
    for ws in wb.worksheets:
        headers = [_s(c.value) for c in ws[1]]
        role = _role(headers)
        if not role:
            continue
        cols = {h: i + 1 for i, h in enumerate(headers) if h}
        columns[ws.title] = cols
        _, act_col, owner_col, status_col, _, due_col, start_col = ROLES[role]
        if role == "kta":
            act_col = next(h for h in headers if h.lower().startswith("kta activities"))
        for r in range(2, ws.max_row + 1):
            values = {h: ws.cell(r, c).value for h, c in cols.items()}
            if role == "access":
                if _s(values.get("Name")) or _s(values.get("SESA")):
                    users.append({h: _s(v) for h, v in values.items()})
                continue
            text = _s(values.get(act_col))
            if not text:
                continue
            due = values.get(due_col) if due_col else None
            start = values.get(start_col) if start_col else None
            activities.append(Activity(
                sheet=ws.title, role=role, row=r, text=text, owner=_s(values.get(owner_col)) if owner_col else "",
                status=_s(values.get(status_col)), due=due.date() if isinstance(due, datetime) else None,
                start=start.date() if isinstance(start, datetime) else None,
                fields={h: _s(v) for h, v in values.items()}))
    wb.close()
    return Runbook(path=path, activities=activities, users=users, columns=columns)


# ───────────── generate the next entity's runbook from a reference go-live ─────────────

@dataclass
class CutoverSpec:
    company_code: str
    name: str
    country_code: str
    country_name: str
    sites: list[str]
    go_live: date
    reference_company_code: str
    reference_country_code: str
    reference_country_name: str
    reference_sites: list[str]
    reference_go_live: date
    users_csv: str = ""
    migration_po_csv: str = ""
    coupa_template: str = ""
    coupa_answers: str = ""
    address: dict[str, str] = field(default_factory=dict)
    owners: dict[str, str] = field(default_factory=dict)  # reference owner name -> this entity's owner
    not_applicable: list[str] = field(default_factory=list)  # activity patterns that don't apply (status N/A)
    base_dir: Path = Path(".")


def load_spec(path: str | Path) -> CutoverSpec:
    path = Path(path)
    data = tomllib.loads(path.read_text(encoding="utf-8"))
    e, c = data.get("entity", {}), data.get("cutover", {})
    for key in ("company_code", "country_code", "country_name"):
        if not e.get(key):
            raise ValueError(f"{path}: [entity] {key} is required")
    for key in ("go_live", "reference_company_code", "reference_go_live"):
        if not c.get(key):
            raise ValueError(f"{path}: [cutover] {key} is required")
    return CutoverSpec(
        company_code=e["company_code"], name=e.get("name", e["company_code"]), country_code=e["country_code"],
        country_name=e["country_name"], sites=list(e.get("sites", [])), go_live=c["go_live"],
        reference_company_code=c["reference_company_code"], reference_country_code=c.get("reference_country_code", ""),
        reference_country_name=c.get("reference_country_name", ""), reference_sites=list(c.get("reference_sites", [])),
        reference_go_live=c["reference_go_live"], users_csv=c.get("users_csv", ""),
        migration_po_csv=c.get("migration_po_csv", ""), coupa_template=c.get("coupa_template", ""),
        coupa_answers=c.get("coupa_answers", ""), address=data.get("address", {}), owners=data.get("owners", {}),
        not_applicable=list(c.get("not_applicable", [])), base_dir=path.parent)


def _replacer(spec: CutoverSpec):
    rules: list[tuple[re.Pattern, str]] = []
    ref, new = spec.reference_sites, spec.sites or [spec.name]
    if len(ref) >= 2:
        for sep in (" & ", " / ", "/", " and "):
            rules.append((re.compile(re.escape(sep.join(ref[:2]))), sep.join(new[:2]) if len(new) > 1 else new[0]))
    for i, site in enumerate(ref):
        rules.append((re.compile(rf"\b{re.escape(site)}\b"), new[min(i, len(new) - 1)]))
    rules.append((re.compile(re.escape(spec.reference_company_code)), spec.company_code))
    for old, new_owner in spec.owners.items():
        rules.append((re.compile(rf"\b{re.escape(old)}\b"), new_owner))
    if spec.reference_country_name:
        rules.append((re.compile(rf"\b{re.escape(spec.reference_country_name)}\b"), spec.country_name))
    if spec.reference_country_code:
        rules.append((re.compile(rf"\b{re.escape(spec.reference_country_code)}\b"), spec.country_code))

    def apply(text: str) -> str:
        for pattern, repl in rules:
            text = pattern.sub(repl, text)
        return text
    return apply


def read_users(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as f:
        return [{k.strip(): (v or "").strip() for k, v in r.items()} for r in csv.DictReader(f)]


def generate_runbook(reference: str | Path, spec: CutoverSpec, out: str | Path) -> dict[str, Any]:
    """Copy the reference runbook for the new entity: names, dates shifted to the new go-live, statuses reset,
    access list replaced with the entity's users. Formatting is kept."""
    out = Path(out)
    wb = openpyxl.load_workbook(reference)
    shift = spec.go_live - spec.reference_go_live
    replace = _replacer(spec)
    counts = {"activities": 0, "dates_shifted": 0, "users": 0, "not_applicable": 0}
    na = [re.compile(p, re.I) for p in spec.not_applicable]
    users = read_users(spec.base_dir / spec.users_csv) if spec.users_csv else []
    for ws in wb.worksheets:
        headers = [_s(c.value) for c in ws[1]]
        role = _role(headers)
        if role is None:
            continue
        status_header = ROLES[role][3]
        status_col = headers.index(status_header) + 1 if status_header in headers else None
        if role == "access":
            for r in range(2, ws.max_row + 1):
                for c in range(1, len(headers) + 1):
                    ws.cell(r, c).value = None
            for i, u in enumerate(users, start=2):
                for c, h in enumerate(headers, start=1):
                    ws.cell(i, c).value = u.get(h, "")
            counts["users"] = len(users)
            continue
        for c, h in enumerate(headers, start=1):  # header text can name the entity too (e.g. "KTA activities for HU01")
            if h:
                ws.cell(1, c).value = replace(h)
        for r in range(2, ws.max_row + 1):
            if not any(ws.cell(r, c).value for c in range(1, len(headers) + 1)):
                continue
            counts["activities"] += 1
            for c in range(1, len(headers) + 1):
                cell = ws.cell(r, c)
                if isinstance(cell.value, datetime):
                    cell.value = cell.value + shift
                    counts["dates_shifted"] += 1
                elif isinstance(cell.value, str):
                    cell.value = replace(cell.value)
            if status_col:
                row_text = " ".join(str(ws.cell(r, c).value or "") for c in range(1, len(headers) + 1))
                if any(p.search(row_text) for p in na):
                    ws.cell(r, status_col).value = "N/A"
                    counts["not_applicable"] += 1
                else:
                    ws.cell(r, status_col).value = "Not Started"
    out.parent.mkdir(parents=True, exist_ok=True)
    wb.save(out)
    return {"runbook": str(out), "shift_days": shift.days, **counts}


# ───────────── write results back ─────────────

def write_results(runbook: Runbook, out: str | Path, results: dict[tuple[str, int], tuple[str, str]]) -> Path:
    """results: (sheet, row) -> (status, evidence). Evidence is prepended to the comments cell."""
    wb = openpyxl.load_workbook(runbook.path)
    for (sheet, row), (status, evidence) in results.items():
        cols = runbook.columns.get(sheet, {})
        role = next((a.role for a in runbook.activities if a.sheet == sheet), None)
        if not role:
            continue
        _, _, _, status_h, comments_h, _, _ = ROLES[role]
        ws = wb[sheet]
        if status and status_h in cols:
            ws.cell(row, cols[status_h]).value = status
        if evidence and comments_h in cols:
            cell = ws.cell(row, cols[comments_h])
            lines = _s(cell.value).splitlines()
            if lines and lines[0].startswith("[P2P Agent"):
                lines = lines[1:]  # replace the agent's previous line, keep the team's own comments
            cell.value = "\n".join([evidence, *lines])
    out = Path(out)
    wb.save(out)
    return out
