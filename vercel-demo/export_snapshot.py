"""Export the cockpit's data to vercel-demo/data/snapshot.json for the hosted demo.

    .venv/Scripts/python vercel-demo/export_snapshot.py

Reads the same run folders the local cockpit reads (rollout/), through the cockpit's own API,
so the hosted page shows exactly what the local one shows. No AI calls, no system access.
"""

from __future__ import annotations

import json
import os
import shutil
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
os.environ.setdefault("P2P_CONFIG_DIR", str(ROOT / "demo" / "config"))
os.chdir(ROOT)

from p2p_agents.agents.copilot import CopilotAgent  # noqa: E402
from p2p_agents.cockpit import Cockpit  # noqa: E402
from p2p_agents.settings import CONFIG_DIR  # noqa: E402
from p2p_agents.workspace import RUNS_DIR  # noqa: E402


def main() -> None:
    cockpit = Cockpit(copilot=CopilotAgent(approve=lambda s: None, config_dir=CONFIG_DIR, runs_root=RUNS_DIR))
    get = lambda path: cockpit.handle("GET", path, {})[1]  # noqa: E731
    runs = get("/api/runs")
    snapshot = {
        "exported": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "runs": runs,
        "details": {r["name"]: get(f"/api/runs/{r['name']}") for r in runs if not r.get("error")},
        "roi": get("/api/roi"),
        "consistency": get("/api/consistency"),
        "watch": get("/api/watch"),
        "templates": get("/api/templates"),
        "envs": get("/api/envs"),
    }
    for r in [*snapshot["runs"], *snapshot["details"].values()]:  # no local paths on a public page
        r["answers"] = Path(str(r.get("answers", ""))).name
    out = Path(__file__).with_name("data")
    out.mkdir(exist_ok=True)
    (out / "snapshot.json").write_text(json.dumps(snapshot, default=str, ensure_ascii=False, indent=1), encoding="utf-8")
    shutil.copyfile(ROOT / "demo" / "documents" / "acme-wave2-company-codes.xlsx", out / "acme-wave2-company-codes.xlsx")
    print(f"wrote {out / 'snapshot.json'} ({len(runs)} roll-outs) and the sample client workbook")


if __name__ == "__main__":
    main()
