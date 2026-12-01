"""Run a cutover runbook: do every activity a system can do, track the rest, write status + evidence back.

Each automatable activity is matched by config/cutover/rules.toml to a handler. A handler runs once per run
(several runbook rows can share it, e.g. the plan row and the checklist row for AP users) and returns
(status, evidence). Rows without a rule keep their owner; the agent lists them per owner with due dates.
Production needs an approval with a change reference, like every other agent in the framework.
"""

from __future__ import annotations

import json
import re
import tomllib
from collections import defaultdict
from dataclasses import dataclass
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any, Callable

import httpx

from p2p_agents.cutover.runbook import Activity, CutoverSpec, Runbook, read_users, write_results
from p2p_agents.settings import CONFIG_DIR, InstanceConfig, load_instance, load_platform

AGENT = "P2P Agent"


@dataclass
class Rule:
    pattern: re.Pattern
    handler: str
    args: dict[str, Any]


def load_rules(config_dir: Path = CONFIG_DIR) -> list[Rule]:
    path = config_dir / "cutover" / "rules.toml"
    if not path.exists():
        path = Path(__file__).resolve().parents[3] / "config" / "cutover" / "rules.toml"
    data = tomllib.loads(path.read_text(encoding="utf-8"))
    return [Rule(re.compile(r["match"]), r["handler"], r.get("args", {})) for r in data.get("rule", [])]


class CutoverAgent:
    def __init__(self, runbook: Runbook, spec: CutoverSpec, *, coupa: str, kta: str | None = None,
                 config_dir: Path = CONFIG_DIR, runs_root: Path = Path("rollout")):
        self.runbook, self.spec, self.config_dir = runbook, spec, config_dir
        self.coupa_inst: InstanceConfig = load_instance(coupa, config_dir)
        self.kta_inst: InstanceConfig | None = load_instance(kta, config_dir) if kta else None
        self.rules = load_rules(config_dir)
        self.run_dir = runs_root / f"cutover-{spec.company_code.lower()}"
        self.run_dir.mkdir(parents=True, exist_ok=True)
        self._coupa = None
        self._done: dict[tuple[str, str], tuple[str, str]] = {}
        self.apply = False
        self.approved_by = ""

    # ───────── system access ─────────
    def coupa(self):
        if self._coupa is None:
            from p2p_agents.connectors.rest import RestConnector
            self._coupa = RestConnector(load_platform("coupa", self.config_dir), self.coupa_inst)
        return self._coupa

    def _coupa_list(self, resource: str) -> list[dict]:
        return self.coupa()._request("GET", f"/api/{resource}", params={"limit": 1000}).json()

    def _kta(self, method: str, resource: str, **kw) -> Any:
        if not self.kta_inst:
            raise RuntimeError("no KTA instance configured (--kta)")
        resp = httpx.request(method, f"{self.kta_inst.base_url.rstrip('/')}/api/{resource}", timeout=60, **kw)
        if resp.status_code >= 400:
            raise RuntimeError(f"KTA {method} {resource}: HTTP {resp.status_code} {resp.text[:200]}")
        return resp.json()

    # ───────── handlers: return (status, evidence) ─────────
    def h_coupa_notifications(self, a: Activity, enabled: bool) -> tuple[str, str]:
        setting = next(s for s in self._coupa_list("settings") if s.get("name") == "invoice_notifications")
        if setting.get("enabled") == enabled:
            return "Completed", f"invoice notifications already {'on' if enabled else 'off'} in {self.coupa_inst.name}"
        if not self.apply:
            return "Planned", f"will switch invoice notifications {'on' if enabled else 'off'}"
        self.coupa()._request("PUT", f"/api/settings/{setting['id']}", json={**setting, "enabled": enabled})
        return "Completed", f"invoice notifications switched {'on' if enabled else 'off'} in {self.coupa_inst.name}"

    def h_coupa_users(self, a: Activity) -> tuple[str, str]:
        wanted = self.runbook.users
        if not wanted:
            return "Blocked", "no users in the access sheet: waiting for the final user list"
        existing = {str(u.get("login", "")).lower(): u for u in self._coupa_list("users")}
        created = updated = 0
        for u in wanted:
            login = (u.get("SESA") or u.get("Email", "")).strip()
            roles = sorted(r.strip() for r in u.get("Roles", "").split(",") if r.strip())
            body = {"login": login, "email": u.get("Email", ""), "fullname": u.get("Name", ""), "roles": roles,
                    "invoicing_license": u.get("Invoicing License", "").lower() in ("yes", "y", "true"),
                    "content_groups": [self.spec.company_code]}
            have = existing.get(login.lower())
            if have is None:
                created += 1
                if self.apply:
                    self.coupa()._request("POST", "/api/users", json=body)
            elif sorted(have.get("roles", [])) != roles or have.get("invoicing_license") != body["invoicing_license"]:
                updated += 1
                if self.apply:
                    self.coupa()._request("PUT", f"/api/users/{have['id']}", json={**have, **body})
        verb = "" if self.apply else "to be "
        status = "Completed" if self.apply or not (created or updated) else "Planned"
        return status, (f"{len(wanted)} users from the access sheet: {created} {verb}created, {updated} {verb}updated "
                        f"(roles + invoicing licence), {len(wanted) - created - updated} already correct")

    def h_coupa_config(self, a: Activity) -> tuple[str, str]:
        """Entity configuration (tax codes, approval chains, lookups, COA) through the tested template roll-out."""
        if not (self.spec.coupa_template and self.spec.coupa_answers):
            return "Blocked", "no Coupa template answers for the entity (set coupa_template / coupa_answers in the spec)"
        from p2p_agents.agents.template_rollout import TemplateRolloutAgent
        from p2p_agents.rollout.verify import summarize
        agent = TemplateRolloutAgent(self.spec.coupa_template, self.spec.base_dir / self.spec.coupa_answers,
                                     self.run_dir / "coupa-config", config_dir=self.config_dir)
        stage = agent.run_stage(self.coupa_inst.name, apply=self.apply, approved_by=self.approved_by or None)
        c = summarize(stage.tests)
        evidence = (f"template {agent.template.name}: {stage.status}; {c['pass']} checks pass, {c['fail']} fail"
                    + (f", {c['pending']} pending" if c.get("pending") else ""))
        return {"passed": "Completed", "planned": "Planned"}.get(stage.status, "Failed"), evidence

    def h_coupa_address(self, a: Activity) -> tuple[str, str]:
        if not self.spec.address:
            return "Blocked", "no [address] for the entity in the spec"
        name = self.spec.address.get("name") or f"{self.spec.company_code} {self.spec.name}"
        if any(x.get("name") == name for x in self._coupa_list("addresses")):
            return "Completed", f"address '{name}' already in {self.coupa_inst.name}"
        if not self.apply:
            return "Planned", f"will create address '{name}'"
        self.coupa()._request("POST", "/api/addresses", json={**self.spec.address, "name": name,
                                                             "company_code": self.spec.company_code})
        return "Completed", f"address '{name}' created in {self.coupa_inst.name}"

    def h_coupa_check(self, a: Activity, resource: str, contains: str) -> tuple[str, str]:
        needle = contains.format(company_code=self.spec.company_code)
        hits = [x for x in self._coupa_list(resource) if needle in json.dumps(x)]
        return (("Completed", f"{len(hits)} {resource} for {needle} found in {self.coupa_inst.name}") if hits else
                ("Blocked", f"no {resource} for {needle} in {self.coupa_inst.name} yet"))

    def h_kta_users(self, a: Activity) -> tuple[str, str]:
        ap = [u for u in self.runbook.users if re.search(r"(?i)\bAP\b", u.get("Roles", ""))]
        if not ap:
            return "Blocked", "no AP users in the access sheet"
        have = {u.get("login") for u in self._kta("GET", "users")}
        new = [{"login": u.get("SESA"), "email": u.get("Email"), "name": u.get("Name"), "role": u.get("Roles")}
               for u in ap if u.get("SESA") not in have]
        if new and self.apply:
            self._kta("POST", "users", json=new)
        return ("Completed" if self.apply or not new else "Planned",
                f"{len(ap)} AP users: {len(new)} {'added to' if self.apply else 'to add to'} capture, {len(ap) - len(new)} present")

    def h_kta_migration_pos(self, a: Activity) -> tuple[str, str]:
        if not self.spec.migration_po_csv or not (self.spec.base_dir / self.spec.migration_po_csv).exists():
            return "Blocked", "waiting for the final migration PO table (input from UNIFY migration)"
        pos = [r.get("PO") or next(iter(r.values())) for r in read_users(self.spec.base_dir / self.spec.migration_po_csv)]
        have = {p.get("po") for p in self._kta("GET", "migration_pos")}
        new = [{"po": p, "company_code": self.spec.company_code} for p in pos if p and p not in have]
        if self.apply:
            if new:
                self._kta("POST", "migration_pos", json=new)
            self._kta("POST", "routing", json={"enabled": True, "rule": "migrated POs only"})
        return ("Completed" if self.apply else "Planned",
                f"{len(pos)} migration POs ({len(new)} new) {'loaded' if self.apply else 'to load'}; routing to Coupa for listed POs only")

    def h_smoke_coupa(self, a: Activity) -> tuple[str, str]:
        if not self.apply:
            return "Planned", "will create a test invoice and read it back"
        inv = self.coupa()._request("POST", "/api/invoices", json={
            "invoice_number": f"SMOKE-{self.spec.company_code}-{datetime.now():%H%M%S}",
            "company_code": self.spec.company_code, "status": "draft", "test": True}).json()
        back = [i for i in self._coupa_list("invoices") if i.get("id") == inv.get("id")]
        return ("In Progress", f"Coupa side OK (test invoice {inv.get('invoice_number')} created and read back); "
                "S/4 posting feedback still to confirm (S/4 connector not connected)") if back else \
               ("Failed", "test invoice not readable after creation")

    def h_go_no_go(self, a: Activity) -> tuple[str, str]:
        return "Ready for decision", "readiness pack prepared by the agent (cutover-readout.md); decision stays with the owner"

    # ───────── run ─────────
    def run(self, *, apply: bool = False, approved_by: str = "", today: date | None = None) -> dict[str, Any]:
        if apply and self.coupa_inst.is_production and not approved_by:
            raise PermissionError(f"{self.coupa_inst.name} is production: needs --approved-by with a change reference")
        self.apply, self.approved_by = apply, approved_by
        today = today or date.today()
        results: dict[tuple[str, int], tuple[str, str]] = {}
        log: list[dict[str, Any]] = []
        human: dict[str, list[Activity]] = defaultdict(list)
        handlers: dict[str, Callable] = {n[2:]: getattr(self, n) for n in dir(self) if n.startswith("h_")}
        stamp = f"[{AGENT} {datetime.now():%d-%b %H:%M}]"
        order = ["coupa_users", "kta_users", "coupa_address", "coupa_config", "coupa_check", "kta_migration_pos",
                 "coupa_notifications", "smoke_coupa", "go_no_go"]
        auto: list[tuple[Activity, Rule]] = []
        mirror: list[tuple[Activity, Rule]] = []
        for a in self.runbook.activities:
            if a.done:
                continue
            rule = None if a.role == "postlive" else next((r for r in self.rules if r.pattern.search(a.text)), None)
            if rule is None and a.role == "checklist":
                continue  # checklist rows summarise plan rows; they're tracked there, not chased twice
            if rule is None:
                human[a.owner or "(no owner)"].append(a)
                late = a.due and a.due < today
                results[(a.sheet, a.row)] = ("", f"{stamp} Owner action{' - OVERDUE' if late else ''}: chased {a.owner or 'owner'}")
            elif a.role == "checklist":
                mirror.append((a, rule))  # the checklist reflects the plan row; it never acts twice
            else:
                auto.append((a, rule))
        # dependencies first (users before approval chains), then by planned date
        auto.sort(key=lambda ar: (ar[0].start or date.min, order.index(ar[1].handler) if ar[1].handler in order else 99))
        auto.sort(key=lambda ar: order.index(ar[1].handler) if ar[1].handler in order[:6] else 99)
        for a, rule in auto:
            key = (rule.handler, json.dumps(rule.args, sort_keys=True))
            if a.start and a.start > today and key not in self._done:
                results[(a.sheet, a.row)] = ("Scheduled", f"{stamp} automated; the agent runs it on {a.start:%d-%b-%Y}")
                log.append({"sheet": a.sheet, "row": a.row, "activity": a.text, "handler": rule.handler,
                            "status": "Scheduled", "evidence": f"runs on {a.start:%d-%b-%Y}"})
                continue
            if key not in self._done:
                try:
                    self._done[key] = handlers[rule.handler](a, **rule.args)
                except Exception as e:  # noqa: BLE001 - recorded on the row, the run carries on
                    self._done[key] = ("Failed", f"{type(e).__name__}: {e}")
            status, evidence = self._done[key]
            results[(a.sheet, a.row)] = (status, f"{stamp} {evidence}")
            log.append({"sheet": a.sheet, "row": a.row, "activity": a.text, "handler": rule.handler,
                        "status": status, "evidence": evidence})
        for a, rule in mirror:
            key = (rule.handler, json.dumps(rule.args, sort_keys=True))
            if key in self._done:
                status, evidence = self._done[key]
                results[(a.sheet, a.row)] = (status, f"{stamp} {evidence}")
        # an applied run updates the working runbook in place (it is the living tracker); a dry run writes a preview copy
        out = write_results(self.runbook, self.runbook.path if apply else
                            self.run_dir / f"{self.runbook.path.stem}-preview.xlsx", results)
        readout = self._readout(log, human, today)
        with (self.run_dir / "audit.jsonl").open("a", encoding="utf-8") as f:
            f.write(json.dumps({"at": datetime.now(timezone.utc).isoformat(), "apply": apply, "approved_by": approved_by,
                                "coupa": self.coupa_inst.name, "results": log}, default=str) + "\n")
        counts: dict[str, int] = defaultdict(int)
        for r in log:
            counts[r["status"]] += 1
        return {"runbook": str(out), "readout": str(readout), "automated": dict(counts),
                "owner_actions": sum(len(v) for v in human.values()),
                "overdue": sum(1 for v in human.values() for x in v if x.due and x.due < today)}

    def _readout(self, log: list[dict], human: dict[str, list[Activity]], today: date) -> Path:
        failed = [r for r in log if r["status"] in ("Failed", "Blocked")]
        overdue = [(o, a) for o, items in human.items() for a in items if a.due and a.due < today]
        ready = not failed and not overdue
        lines = [f"# Cutover readout — {self.spec.company_code} {self.spec.name}", "",
                 f"Go-live {self.spec.go_live:%d-%b-%Y} · generated {datetime.now():%d-%b-%Y %H:%M} by {AGENT} · "
                 f"Coupa: {self.coupa_inst.name}", "",
                 f"**Recommendation: {'ready for Go/No-Go' if ready else 'NOT ready — see blockers'}** (the decision stays with the owner)", "",
                 "## Done or planned by the agent", "", "| Activity | Status | Evidence |", "|---|---|---|"]
        seen = set()
        from p2p_agents.cutover.runbook import ROLES
        for a in self.runbook.activities:  # done by the agent in earlier runs (the runbook is the living tracker)
            note = a.fields.get(ROLES[a.role][4], "") if a.role in ROLES else ""
            if a.done and a.role != "checklist" and note.startswith(f"[{AGENT}"):
                seen.add((a.text, a.status))
                lines.append(f"| {a.text[:80]} | {a.status} | {note.splitlines()[0][:160]} |")
        for r in log:
            if (r["activity"], r["status"]) in seen:
                continue
            seen.add((r["activity"], r["status"]))
            lines.append(f"| {r['activity'][:80]} | {r['status']} | {r['evidence'][:160]} |")
        lines += ["", "## Blockers", ""] + ([f"- **{r['activity'][:90]}**: {r['evidence']}" for r in failed] or ["- none"])
        lines += ["", "## Owner actions (chased by the agent)", ""]
        for owner, items in sorted(human.items(), key=lambda kv: kv[0]):
            lines.append(f"**{owner}**")
            lines += [f"- {a.text[:110]}" + (f" — due {a.due:%d-%b}" if a.due else "") +
                      (" — **OVERDUE**" if a.due and a.due < today else "") for a in items]
            lines.append("")
        path = self.run_dir / "cutover-readout.md"
        path.write_text("\n".join(lines), encoding="utf-8")
        return path
