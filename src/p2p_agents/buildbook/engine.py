"""Build-book automation: derive a new entity's Process Director configuration, deploy it through a transport
(DEV -> release -> import into QA -> PROD after approval), verify every object by reading it back, and fill the
build book. Also: fill the book "as-built" from what a system contains.
"""

from __future__ import annotations

import json
import tomllib
from dataclasses import dataclass, field
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any

from p2p_agents.buildbook.book import Book, BookObject, ObjectResult, ObjectTable, write_book
from p2p_agents.buildbook.sap import SapPd

AGENT = "P2P Agent"


@dataclass
class Entity:
    """The new company code / entity, and what differs from the reference build."""
    company_code: str
    name: str
    country: str = ""
    reference_company_code: str = ""  # rows of the reference entity are copied for the new one
    project: str = ""
    change_reference: str = ""
    rows: dict[str, list[dict[str, str]]] = field(default_factory=dict)  # extra entries per object sheet
    scope: dict[str, str] = field(default_factory=dict)  # sheet -> "required" / "not required" (overrides the book)
    jobs: dict[str, dict[str, str]] = field(default_factory=dict)  # M101 -> {program, variant, frequency}


def load_entity(path: str | Path) -> Entity:
    data = tomllib.loads(Path(path).read_text(encoding="utf-8"))
    e = data.get("entity", {})
    if not e.get("company_code"):
        raise ValueError(f"{path}: [entity] company_code is required")
    return Entity(company_code=e["company_code"], name=e.get("name", e["company_code"]), country=e.get("country", ""),
                  reference_company_code=e.get("reference_company_code", ""), project=e.get("project", ""),
                  change_reference=e.get("change_reference", ""),
                  rows={k: [{c: str(v) for c, v in r.items()} for r in v] for k, v in data.get("rows", {}).items()},
                  scope={k: str(v) for k, v in data.get("scope", {}).items()}, jobs=data.get("jobs", {}))


def in_scope(o: BookObject, entity: Entity | None) -> bool:
    override = (entity.scope.get(o.sheet, "") if entity else "").strip().lower()
    if override:
        return override != "not required"
    return o.in_scope


def _row_key(columns: list[str], row: dict[str, str]) -> tuple[str, ...]:
    return tuple((row.get(c) or "").strip() for c in columns)


def desired_rows(table: ObjectTable, entity: Entity) -> list[dict[str, str]]:
    """Reference entries + copies of the reference company code's entries + the entity's own entries."""
    rows = [dict(r) for r in table.rows]
    cc = table.company_code_column
    if cc and entity.reference_company_code:
        rows += [{**r, cc: entity.company_code} for r in table.rows if r.get(cc) == entity.reference_company_code]
    for extra in entity.rows.get(table.sheet, []):
        unknown = set(extra) - set(table.columns)
        if unknown:
            raise ValueError(f"{table.sheet}: unknown column(s) {sorted(unknown)}; the sheet has {table.columns}")
        rows.append({c: extra.get(c, "") for c in table.columns})
    seen, out = set(), []
    for r in rows:  # de-duplicate, keep order
        k = _row_key(table.columns, r)
        if k not in seen:
            seen.add(k)
            out.append(r)
    return out


def missing_rows(table: ObjectTable, desired: list[dict[str, str]], actual: list[dict[str, str]]) -> list[dict[str, str]]:
    have = {_row_key(table.columns, r) for r in actual}
    return [r for r in desired if _row_key(table.columns, r) not in have]


@dataclass
class StageReport:
    instance: str
    transport: str = ""
    written: int = 0
    verified: int = 0
    failed: list[str] = field(default_factory=list)  # sheets that don't match after deployment
    jobs: list[str] = field(default_factory=list)
    status: str = "planned"


class BuildBookAgent:
    def __init__(self, book: Book, runs_root: Path = Path("rollout")):
        self.book = book
        self.runs_root = runs_root

    # ───────── plan ─────────
    def plan(self, entity: Entity, system: SapPd) -> dict[str, list[dict[str, str]]]:
        """Per object sheet: the entries the system is missing for this entity."""
        plan = {}
        for o in self.book.objects:
            if o.kind != "transport" or not in_scope(o, entity) or o.sheet not in self.book.tables:
                continue
            table = self.book.tables[o.sheet]
            missing = missing_rows(table, desired_rows(table, entity), system.read_table(o.sheet))
            if missing:
                plan[o.sheet] = missing
        return plan

    # ───────── deploy ─────────
    def deploy(self, entity: Entity, stages: list[SapPd], *, apply: bool = False, approved_by: str = "") -> dict[str, Any]:
        """DEV gets the changes in a transport; later stages get that transport imported, never direct edits."""
        if not stages:
            raise ValueError("at least one SAP system is required")
        run_dir = self.runs_root / f"buildbook-{entity.company_code.lower()}"
        run_dir.mkdir(parents=True, exist_ok=True)
        for s in stages:
            if s.instance.is_production and not approved_by:
                raise PermissionError(f"{s.name} is production: deploying needs an approval with a change reference "
                                      "(--approved-by CAB-...)")
        plan = self.plan(entity, stages[0])
        reports = [StageReport(s.name) for s in stages]
        summary: dict[str, Any] = {"entity": entity.company_code, "plan": {k: len(v) for k, v in plan.items()},
                                   "entries_to_add": sum(len(v) for v in plan.values()), "applied": apply,
                                   "run_dir": str(run_dir)}
        if not apply:
            summary["stages"] = [r.__dict__ for r in reports]
            return summary

        audit = run_dir / "audit.jsonl"

        def log(**kw):
            with audit.open("a", encoding="utf-8") as f:
                f.write(json.dumps({"at": datetime.now(timezone.utc).isoformat(), **kw}, default=str) + "\n")
        transport = task = ""
        carried: dict[str, int] = {k: len(v) for k, v in plan.items()}  # entries per object carried by the transport
        dev, dev_rep = stages[0], reports[0]
        if plan:
            tr = dev.create_transport(f"{entity.project or 'P2P'} {entity.company_code} Process Director build "
                                      f"{entity.change_reference}".strip())
            transport, task = tr["transport"], tr.get("task", "")
            for sheet, rows in plan.items():
                dev_rep.written += dev.write_rows(sheet, self.book.tables[sheet].columns, rows, transport)
                log(stage=dev.name, action="write", sheet=sheet, rows=len(rows), transport=transport)
        else:  # nothing new in DEV: promote the transport of the earlier run (e.g. now approved for PROD)
            previous = run_dir / "summary.json"
            if previous.exists():
                old = json.loads(previous.read_text(encoding="utf-8"))
                transport, task = old.get("transport", ""), old.get("task", "")
                carried = old.get("plan", {})
        dev_rep.transport = transport
        self._verify(entity, dev, dev_rep)
        self._jobs(entity, dev, dev_rep, log)
        if plan and transport and not dev_rep.failed:
            dev.release(transport)
            log(stage=dev.name, action="release", transport=transport)
        for system, rep in zip(stages[1:], reports[1:]):
            if dev_rep.failed:
                rep.status = "blocked"
                rep.failed = [f"not imported: {dev.name} failed verification"]
                continue
            needs_import = bool(self.plan(entity, system))
            if transport and needs_import:
                system.import_transport(transport, dev)
                log(stage=system.name, action="import", transport=transport, approved_by=approved_by or None)
            rep.transport = transport
            self._verify(entity, system, rep)
            self._jobs(entity, system, rep, log)

        results = self._results(entity, stages, reports, carried, transport, task)
        summary["plan"] = carried
        out = write_book(
            self.book, run_dir / f"PD_Build_{entity.company_code}.xlsx", results,
            transports=[{"transport": transport, "type": "Customizing",
                         "description": f"{entity.company_code} Process Director build ({sum(carried.values())} entries)"}]
            if transport else [],
            revision={"version": str(datetime.now().strftime("%Y.%m.%d")), "reference": entity.change_reference or entity.project,
                      "reason": f"{entity.company_code} {entity.name}: built and verified by {AGENT} in "
                                f"{', '.join(s.name for s in stages)}"})
        summary.update(stages=[r.__dict__ for r in reports], transport=transport, task=task, book=str(out),
                       report=str(self._report(run_dir, entity, stages, reports, results)))
        (run_dir / "summary.json").write_text(json.dumps(summary, indent=2, default=str), encoding="utf-8")
        return summary

    def _verify(self, entity: Entity, system: SapPd, rep: StageReport) -> None:
        for o in self.book.objects:
            if o.kind != "transport" or not in_scope(o, entity) or o.sheet not in self.book.tables:
                continue
            table = self.book.tables[o.sheet]
            if missing_rows(table, desired_rows(table, entity), system.read_table(o.sheet)):
                rep.failed.append(o.sheet)
            else:
                rep.verified += 1
        rep.status = "failed" if rep.failed else "passed"

    def _jobs(self, entity: Entity, system: SapPd, rep: StageReport, log) -> None:
        existing = {j.get("name") for j in system.jobs()}
        for o in self.book.objects:
            if o.kind != "job" or not in_scope(o, entity):
                continue
            spec = entity.jobs.get(o.sheet, {})
            if not spec.get("program"):
                continue  # program/variant not supplied: reported as pending input, not guessed
            name = spec.get("name") or f"ZPD_{entity.company_code}_{o.sheet}"
            if name not in existing:
                system.schedule_job({"name": name, "program": spec["program"], "variant": spec.get("variant", ""),
                                     "frequency": spec.get("frequency", "daily"), "description": o.description})
                log(stage=system.name, action="schedule_job", job=name, program=spec["program"])
            rep.jobs.append(o.sheet)

    def _results(self, entity: Entity, stages: list[SapPd], reports: list[StageReport],
                 plan: dict[str, int], transport: str, task: str) -> dict[str, ObjectResult]:
        today = date.today()
        envs = ", ".join(s.name for s in stages)
        results: dict[str, ObjectResult] = {}
        last = stages[-1]
        for o in self.book.objects:
            if not in_scope(o, entity):
                results[o.key] = ObjectResult(o.key, doc_status="Not Required", sys_status="Not Required")
                continue
            if o.kind == "transport":
                failed_in = [r.instance for r in reports if o.sheet in r.failed or r.status == "blocked"]
                written = plan.get(o.sheet, 0)
                ok = not failed_in
                note = (f"{written} entr{'y' if written == 1 else 'ies'} added for {entity.company_code} in {transport}; "
                        if written else "Already configured, no change needed; ")
                note += f"verified in {envs}" if ok else f"verification FAILED in {', '.join(failed_in)}"
                rows = last.read_table(o.sheet) if o.sheet in self.book.tables else None
                results[o.key] = ObjectResult(
                    o.key, doc_status="Completed", sys_status="Completed" if ok else "Failed", start=today, end=today,
                    owner=AGENT, transport=transport if written else "", task=task if written else "",
                    comments=f"[{AGENT} {today:%d-%b-%Y}] {note}", rows=rows)
            elif o.kind == "job":
                done = all(o.sheet in r.jobs for r in reports)
                results[o.key] = ObjectResult(
                    o.key, doc_status="Completed" if done else o.doc_status, sys_status="Completed" if done else "Pending Input",
                    start=today if done else None, end=today if done else None, owner=AGENT if done else "",
                    comments=f"[{AGENT}] " + (f"job scheduled in {envs}" if done else
                                              "Pending input: job program and variant from Basis "
                                              f"(add [jobs.{o.sheet}] to the entity file) - the agent then schedules it"))
            else:
                results[o.key] = ObjectResult(
                    o.key, comments=f"[{AGENT}] Outside SAP ({o.module}): {o.description}. Not automatable from SAP; "
                                    "tracked as a manual step for the ReadSoft/capture admin.")
        return results

    def _report(self, run_dir: Path, entity: Entity, stages: list[SapPd], reports: list[StageReport],
                results: dict[str, ObjectResult]) -> Path:
        counts: dict[str, int] = {}
        for r in results.values():
            if r.sys_status:
                counts[r.sys_status] = counts.get(r.sys_status, 0) + 1
        lines = [f"# Process Director build — {entity.company_code} {entity.name}", "",
                 f"Generated {datetime.now():%d-%b-%Y %H:%M} by {AGENT}.", "", "## Environments", "",
                 "| System | Status | Transport | Entries written | Objects verified | Failed | Jobs |", "|---|---|---|---|---|---|---|"]
        for s, r in zip(stages, reports):
            lines.append(f"| {s.name} | {r.status} | {r.transport or '-'} | {r.written} | {r.verified} | "
                         f"{', '.join(r.failed) or '-'} | {len(r.jobs)} |")
        lines += ["", "## Objects", "", " · ".join(f"{k}: {v}" for k, v in sorted(counts.items())), "",
                  "## Still needs a person", ""]
        todo = [(o, results[o.key]) for o in self.book.objects if o.key in results
                and results[o.key].sys_status in ("Pending Input", "Failed", "")]
        lines += [f"- **{o.sheet or o.module}** {o.description}: {r.comments}" for o, r in todo if in_scope(o, entity)] or ["- nothing"]
        path = run_dir / "report.md"
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        return path

    # ───────── as-built ─────────
    def as_built(self, system: SapPd, out: str | Path) -> dict[str, Any]:
        """Fill the book from what the system contains: every object sheet and its status."""
        results, filled, empty = {}, 0, 0
        today = date.today()
        for o in self.book.objects:
            if o.kind != "transport" or o.sheet not in self.book.tables:
                continue
            rows = system.read_table(o.sheet)
            if rows:
                filled += 1
            elif o.in_scope:
                empty += 1
            results[o.key] = ObjectResult(
                o.key, rows=rows,
                sys_status=("Completed" if rows else "Not Configured") if o.in_scope else "Not Required",
                comments=f"[{AGENT} {today:%d-%b-%Y}] as-built from {system.name}: {len(rows)} entries")
        path = write_book(self.book, out, results, transports=[],
                          revision={"version": today.strftime("%Y.%m.%d"), "reference": system.name,
                                    "reason": f"As-built documentation read from {system.name} by {AGENT}"})
        return {"book": str(path), "objects_with_entries": filled, "in_scope_but_empty": empty}
