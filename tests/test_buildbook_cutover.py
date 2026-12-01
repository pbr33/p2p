"""Build-book and cutover automation, on small synthetic workbooks (never the client files)."""

from __future__ import annotations

from datetime import date, datetime
from pathlib import Path

import openpyxl
import pytest

from p2p_agents.buildbook import load_book
from p2p_agents.buildbook.engine import BuildBookAgent, Entity, desired_rows, load_entity
from p2p_agents.buildbook.sap import SapPd
from p2p_agents.cutover.engine import CutoverAgent, load_rules
from p2p_agents.cutover.runbook import generate_runbook, load_runbook, load_spec
from p2p_agents.settings import InstanceConfig


# ───────────── fixtures ─────────────

def make_book(path: Path) -> Path:
    wb = openpyxl.Workbook()
    idx = wb.active
    idx.title = "Build Details  (2)"
    idx.append(["Sl No", "WP Details", "Readsoft Module", "IMG Object", "Discription", "Transaction Code", "Object Sheet No",
                "Activity", "Build Document status", "System configuration Status", "Start Date", "End Date", "Change Owner",
                "Transport No", "Task No", "Comments", "Effort Required in Hours"])
    idx.append([1, "WP0", "PDAP", "/COCKPIT/C07", "Set Automatic Posting Procedure", "/COCKPIT/C07", "T105", "Transportable",
                "Completed", "Completed"])
    idx.append([2, "WP0", "PDAP", "/COCKPIT/C11", "Creating document types", "/COCKPIT/C11", "T113", "Transportable",
                "Completed", "Completed"])
    idx.append([3, "WP3", "PDAP", "/COCKPIT/C15", "Set Tax Code Finder", "/COCKPIT/C15", "T104", "Transportable",
                "Not Required", "Not Required"])
    idx.append([4, "WP1", "SAP", "Job", "Schedule reminder mails", "SM36", "M105", "Manual Activity", "To be Started", "To be Started"])
    idx.append([5, "WP1", "RSC-SCAN", "Scan", "Install FlexLm", None, None, None, "To be Started", "To be Started"])
    for name, img, title, cols, rows in [
        ("T105", "/COCKPIT/C07", "Set Automatic Posting Procedure", ["Company Code", "PD Doc Type", "Posting FI", "Posting MM"],
         [[None, "OC", "04", "02"], ["HU01", "OD", "05", "04"]]),
        ("T113", "/COCKPIT/C11", "Creating document types", ["PD Document Type", "Description"], [["OC", "OCR"], ["OD", "FI"]]),
        ("T104", "/COCKPIT/C15", "Set Tax Code Finder", ["Country", "Tax Code"], []),
    ]:
        ws = wb.create_sheet(name)
        ws["A1"] = "Home"
        ws.append([img, title, img])
        ws.append([])
        ws.append(cols)
        for r in rows:
            ws.append(r)
    for name, header in (("Transport Details ", ["Sl No.", "Transport No.", "Transport Discription", "Type"]),
                         ("Revision History", ["Version", "Project/CHR No.", "Reason for Up version"])):
        ws = wb.create_sheet(name)
        ws.append(header)
    wb.save(path)
    return path


class FakeSap(SapPd):
    """In-memory SAP PD system with transports (shared registry, like a TMS domain)."""
    registry: dict = {}

    def __init__(self, name: str, tables: dict, production: bool = False):
        super().__init__(InstanceConfig(name=name, platform="sap_pd", is_production=production))
        self.tables = {k: [dict(r) for r in v] for k, v in tables.items()}
        self._jobs: list[dict] = []
        self.imports: list[str] = []

    def read_table(self, sheet):
        return [dict(r) for r in self.tables.get(sheet, [])]

    def write_rows(self, sheet, columns, rows, transport):
        tr = self.registry[transport]
        assert tr["status"] == "modifiable" and tr["source"] is self
        self.tables.setdefault(sheet, []).extend(rows)
        tr["entries"].append((sheet, rows))
        return len(rows)

    def create_transport(self, description):
        tr = f"TRDK{900100 + len(self.registry) * 2}"
        self.registry[tr] = {"source": self, "status": "modifiable", "entries": []}
        return {"transport": tr, "task": tr + "T"}

    def release(self, transport):
        self.registry[transport]["status"] = "released"
        return {}

    def import_transport(self, transport, source):
        tr = self.registry[transport]
        assert tr["status"] == "released", "only released transports can be imported"
        for sheet, rows in tr["entries"]:
            self.tables.setdefault(sheet, []).extend(r for r in rows if r not in self.tables.get(sheet, []))
        self.imports.append(transport)
        return {}

    def schedule_job(self, job):
        self._jobs.append(job)
        return job

    def jobs(self):
        return self._jobs


@pytest.fixture
def book(tmp_path):
    return load_book(make_book(tmp_path / "book.xlsx"))


def landscape(book):
    FakeSap.registry = {}
    ref = {s: t.rows for s, t in book.tables.items()}
    return FakeSap("pd-dev", ref), FakeSap("pd-qa", ref), FakeSap("pd-prod", ref, production=True)


ENTITY = Entity(company_code="CZ01", name="Czech (test)", reference_company_code="HU01",
                rows={"T113": [{"PD Document Type": "DP", "Description": "Down payment"}]},
                jobs={"M105": {"program": "ZREMIND", "variant": "CZ01"}})


# ───────────── build book ─────────────

def test_book_index_and_kinds(book):
    assert [o.kind for o in book.objects] == ["transport", "transport", "transport", "job", "manual"]
    assert book.tables["T105"].company_code_column == "Company Code"
    assert book.summary()["in_scope"] == 4


def test_desired_rows_copy_reference_company_code_and_add_entity_rows(book):
    rows = desired_rows(book.tables["T105"], ENTITY)
    assert {"Company Code": "CZ01", "PD Doc Type": "OD", "Posting FI": "05", "Posting MM": "04"} in rows
    assert len(rows) == 3  # generic + HU01 + the CZ01 copy
    with pytest.raises(ValueError, match="unknown column"):
        desired_rows(book.tables["T113"], Entity("X1", "x", rows={"T113": [{"Nope": "1"}]}))


def test_deploy_dev_then_qa_through_one_transport(book, tmp_path):
    dev, qa, _ = landscape(book)
    agent = BuildBookAgent(book, runs_root=tmp_path)
    dry = agent.deploy(ENTITY, [dev, qa])
    assert dry["entries_to_add"] == 2 and not dry["applied"]
    assert all(r["Company Code"] != "CZ01" for r in dev.read_table("T105"))  # dry run changed nothing

    r = agent.deploy(ENTITY, [dev, qa], apply=True)
    assert [s["status"] for s in r["stages"]] == ["passed", "passed"]
    tr = r["transport"]
    assert qa.imports == [tr]  # QA only receives the released transport, no direct edits
    assert any(row["Company Code"] == "CZ01" for row in qa.read_table("T105"))
    assert dev.jobs() and qa.jobs()  # M105 scheduled in both

    wb = openpyxl.load_workbook(r["book"])
    idx = wb["Build Details  (2)"]
    assert idx["G2"].value == "T105" and idx["J2"].value == "Completed" and idx["N2"].value == tr
    assert idx["J4"].value == "Not Required"
    assert "Outside SAP" in idx["P6"].value  # the ReadSoft scan install stays manual, said so plainly
    assert wb["Transport Details "]["B2"].value == tr
    assert any(c.value == "CZ01" for c in wb["T105"]["A"])


def test_production_needs_approval_then_promotes_existing_transport(book, tmp_path):
    dev, qa, prod = landscape(book)
    agent = BuildBookAgent(book, runs_root=tmp_path)
    first = agent.deploy(ENTITY, [dev, qa], apply=True)
    with pytest.raises(PermissionError):
        agent.deploy(ENTITY, [dev, qa, prod], apply=True)
    r = agent.deploy(ENTITY, [dev, qa, prod], apply=True, approved_by="CAB-1")
    assert r["entries_to_add"] == 0 and r["transport"] == first["transport"]
    assert prod.imports == [first["transport"]] and qa.imports == [first["transport"]]  # QA not imported twice
    assert r["stages"][-1]["status"] == "passed"


def test_job_without_program_is_pending_input_not_guessed(book, tmp_path):
    dev, qa, _ = landscape(book)
    entity = Entity(company_code="CZ01", name="x", reference_company_code="HU01")
    r = BuildBookAgent(book, runs_root=tmp_path).deploy(entity, [dev], apply=True)
    assert not dev.jobs()
    assert openpyxl.load_workbook(r["book"])["Build Details  (2)"]["J5"].value == "Pending Input"


def test_load_entity_file(tmp_path):
    p = tmp_path / "e.toml"
    p.write_text('[entity]\ncompany_code = "CZ01"\nreference_company_code = "HU01"\n'
                 '[[rows.T113]]\n"PD Document Type" = "DP"\nDescription = "x"\n[jobs.M105]\nprogram = "Z"\n', encoding="utf-8")
    e = load_entity(p)
    assert e.rows["T113"][0]["PD Document Type"] == "DP" and e.jobs["M105"]["program"] == "Z"


# ───────────── cutover ─────────────

def make_runbook(path: Path) -> Path:
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "MTP(Plan)"
    ws.append(["Release Activity Description", "Module/System", "Environment", "Owner", "Dependent Stakeholders",
               "Pre-requisites", "Target Start Date", "ETA to Complete", "Status", "Cutover Step Description",
               "Risk/Blocker", "Comments/Notes"])
    d = lambda m, day: datetime(2026, m, day)  # noqa: E731
    rows = [
        ("AP User Access & Invoicing Licenses - HU01", "Pooja / Richard", d(10, 21), d(10, 27), "Completed", "Use access sheet"),
        ("Hungary Tax Codes & Tax Rates", "Shrey", d(10, 21), d(10, 27), "In Progress", ""),
        ("Disable invoice-specific notifications before cutover invoice upload", "Shrey", d(10, 30), d(11, 1), "Not Started", ""),
        ("Exchange-rate interim AP workaround", "Richard", d(10, 21), d(10, 30), "Completed", ""),
        ("Monitor migration-PO routing", "Ramya", d(11, 2), d(11, 2), "Not Started", ""),
        ("Go-Live execution - HU01 Hungary (Prodax & Zala)", "Altaaf", d(11, 2), d(11, 2), "Not Started", ""),
    ]
    for text, owner, start, eta, status, note in rows:
        ws.append([text, "COUPA", "Production", owner, "", "", start, eta, status, "", "", note])
    acc = wb.create_sheet("COUPA Access")
    acc.append(["Name", "SESA", "Email", "Region / Plant", "Invoicing License", "Roles"])
    acc.append(["Real Person", "SESA1", "real@x.com", "HU01", "Yes", "AP VQM"])
    wb.save(path)
    return path


def make_spec(tmp_path: Path) -> Path:
    (tmp_path / "users.csv").write_text("Name,SESA,Email,Region / Plant,Invoicing License,Roles\n"
                                        "Test One,SESA9,t1@example.com,CZ01,Yes,AP Invoice Processing\n", encoding="utf-8")
    p = tmp_path / "spec.toml"
    p.write_text(
        '[entity]\ncompany_code = "CZ01"\nname = "Czech"\ncountry_code = "CZ"\ncountry_name = "Czech Republic"\n'
        'sites = ["Brno", "Pisek"]\n[cutover]\ngo_live = 2027-02-01\nreference_company_code = "HU01"\n'
        'reference_country_code = "HU"\nreference_country_name = "Hungary"\nreference_sites = ["Prodax", "Zala"]\n'
        "reference_go_live = 2026-11-02\nusers_csv = \"users.csv\"\nnot_applicable = ['(?i)exchange-rate']\n"
        '[owners]\n"Richard" = "Petra"\n', encoding="utf-8")
    return p


def test_generate_runbook_for_next_entity(tmp_path):
    spec = load_spec(make_spec(tmp_path))
    out = tmp_path / "cz.xlsx"
    r = generate_runbook(make_runbook(tmp_path / "hu.xlsx"), spec, out)
    assert r["shift_days"] == 91 and r["users"] == 1 and r["not_applicable"] == 1
    rb = load_runbook(out)
    texts = [a.text for a in rb.activities]
    assert "Go-Live execution - CZ01 Czech Republic (Brno & Pisek)" in texts
    assert "Czech Republic Tax Codes & Tax Rates" in texts
    tax = next(a for a in rb.activities if a.text.startswith("Czech"))
    assert tax.start == date(2027, 1, 20) and tax.status == "Not Started"
    assert next(a for a in rb.activities if "Exchange-rate" in a.text).status == "N/A"
    assert rb.activities[0].owner == "Pooja / Petra"
    assert rb.users == [{"Name": "Test One", "SESA": "SESA9", "Email": "t1@example.com", "Region / Plant": "CZ01",
                         "Invoicing License": "Yes", "Roles": "AP Invoice Processing"}]  # the reference people are gone


def test_rules_are_narrow():
    rules = load_rules()
    match = lambda text: next((r.handler for r in rules if r.pattern.search(text)), None)  # noqa: E731
    assert match("AP User Access & Invoicing Licenses - CZ01") == "coupa_users"
    assert match("Upload migration PO list and configure routing validation") == "kta_migration_pos"
    assert match("Monitor APS/KTA mailbox, OCR and migration-PO routing") is None
    assert match("Receive final CZ migration PO table") is None
    assert match("Get list of APS/KTA Production users") is None
    assert match("Re-enable invoice-specific notifications for requestors") == "coupa_notifications"


def test_runner_is_date_aware_and_updates_the_tracker(tmp_path, monkeypatch):
    spec = load_spec(make_spec(tmp_path))
    out = tmp_path / "cz.xlsx"
    generate_runbook(make_runbook(tmp_path / "hu.xlsx"), spec, out)
    calls = []
    monkeypatch.setattr(CutoverAgent, "h_coupa_users", lambda self, a: calls.append("users") or ("Completed", "1 user created"))
    monkeypatch.setattr(CutoverAgent, "h_coupa_config", lambda self, a: calls.append("config") or ("Completed", "31 checks pass"))
    monkeypatch.setattr(CutoverAgent, "h_coupa_notifications",
                        lambda self, a, enabled: calls.append(f"notif-{enabled}") or ("Completed", "off"))
    monkeypatch.setattr("p2p_agents.cutover.engine.load_instance",
                        lambda name, cfg=None: InstanceConfig(name=name, platform="coupa"))
    agent = CutoverAgent(load_runbook(out), spec, coupa="coupa-qa", runs_root=tmp_path)
    r = agent.run(apply=True, today=date(2027, 1, 22))
    assert calls == ["users", "config"]  # users before configuration; notifications not due yet
    assert r["automated"] == {"Completed": 2, "Scheduled": 1}
    rb = load_runbook(out)  # the tracker was updated in place
    assert next(a for a in rb.activities if a.text.startswith("AP User")).status == "Completed"
    assert next(a for a in rb.activities if a.text.startswith("Disable")).status == "Scheduled"
    calls.clear()
    agent2 = CutoverAgent(load_runbook(out), spec, coupa="coupa-qa", runs_root=tmp_path)
    agent2.run(apply=True, today=date(2027, 1, 29))
    assert calls == ["notif-False"]  # done items are not redone; the due one runs on its date
