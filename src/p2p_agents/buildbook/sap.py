"""SAP Process Director system access: customizing tables, transport requests and background jobs.

`SapPdClient` talks to an HTTP endpoint with the operations below. In the demo that endpoint is
demo/mock_server.py (/sap-<instance>/...). For a real SAP system the same operations map to RFC:

    read_table      -> RFC_READ_TABLE (or a custom read FM) on the /COCKPIT/ customizing table of the object
    write_rows      -> a custom RFC-enabled FM that maintains the view and records the keys in the task
                       (or BDC on SM30 / the /COCKPIT/ transaction)
    create_transport-> TR_INSERT_REQUEST_WITH_TASKS
    release         -> TR_RELEASE_REQUEST
    import_transport-> TMS_MGR_IMPORT_TR_REQUEST (on the target system's TMS domain controller)
    schedule_job    -> BAPI_XBP_JOB_OPEN / _ADD_ABAP_STEP / _CLOSE / _START_ASAP (XBP)

`RfcSapPd` is the place to implement those with pyrfc once an RFC user exists; the engine only uses the
methods of `SapPd`, so nothing else changes.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

import httpx

from p2p_agents.settings import InstanceConfig


class SapPd(ABC):
    def __init__(self, instance: InstanceConfig):
        self.instance = instance

    @property
    def name(self) -> str:
        return self.instance.name

    @abstractmethod
    def read_table(self, sheet: str) -> list[dict[str, str]]: ...

    @abstractmethod
    def write_rows(self, sheet: str, columns: list[str], rows: list[dict[str, str]], transport: str) -> int: ...

    @abstractmethod
    def create_transport(self, description: str) -> dict[str, str]: ...

    @abstractmethod
    def release(self, transport: str) -> dict[str, Any]: ...

    @abstractmethod
    def import_transport(self, transport: str, source: "SapPd") -> dict[str, Any]: ...

    @abstractmethod
    def schedule_job(self, job: dict[str, str]) -> dict[str, Any]: ...

    @abstractmethod
    def jobs(self) -> list[dict[str, Any]]: ...


class SapPdClient(SapPd):
    """HTTP access (the demo SAP system in demo/mock_server.py, or an RFC-to-REST gateway)."""

    def __init__(self, instance: InstanceConfig, transport: httpx.BaseTransport | None = None):
        super().__init__(instance)
        if not instance.base_url:
            raise ValueError(f"instance {instance.name}: base_url is required")
        headers = {}
        if instance.api_key_env:
            headers[instance.api_key_header] = instance.secret(instance.api_key_env)
        self.http = httpx.Client(base_url=instance.base_url.rstrip("/"), headers=headers, timeout=60, transport=transport)

    def _call(self, method: str, path: str, **kw) -> Any:
        resp = self.http.request(method, path, **kw)
        if resp.status_code >= 400:
            raise RuntimeError(f"{self.name}: {method} {path} failed with HTTP {resp.status_code}: {resp.text[:300]}")
        return resp.json()

    def read_table(self, sheet: str) -> list[dict[str, str]]:
        return self._call("GET", f"/tables/{sheet}").get("rows", [])

    def write_rows(self, sheet: str, columns: list[str], rows: list[dict[str, str]], transport: str) -> int:
        body = self._call("POST", f"/tables/{sheet}", json={"columns": columns, "rows": rows, "transport": transport})
        return int(body.get("written", 0))

    def create_transport(self, description: str) -> dict[str, str]:
        return self._call("POST", "/transports", json={"description": description, "type": "Customizing"})

    def release(self, transport: str) -> dict[str, Any]:
        return self._call("POST", f"/transports/{transport}/release")

    def import_transport(self, transport: str, source: SapPd) -> dict[str, Any]:
        return self._call("POST", f"/transports/{transport}/import", json={"source": source.instance.base_url})

    def schedule_job(self, job: dict[str, str]) -> dict[str, Any]:
        return self._call("POST", "/jobs", json=job)

    def jobs(self) -> list[dict[str, Any]]:
        return self._call("GET", "/jobs")


class RfcSapPd(SapPd):  # pragma: no cover - needs an SAP system and the SAP NW RFC SDK
    """Real SAP over RFC (pyrfc). Implement once the RFC user and the /COCKPIT/ table mapping are agreed."""

    def _todo(self, *_a, **_k):
        raise NotImplementedError(
            "RFC access is not configured yet: install pyrfc + SAP NW RFC SDK, add ashost/sysnr/client and an RFC "
            "user to the instance, and map each object sheet to its /COCKPIT/ view (config/buildbook/pd-objects.toml)")

    read_table = write_rows = create_transport = release = import_transport = schedule_job = jobs = _todo  # type: ignore[assignment]


def connect(instance: InstanceConfig) -> SapPd:
    return RfcSapPd(instance) if instance.base_url.startswith("rfc://") else SapPdClient(instance)
