"""
Shared utilities for the Home Assistant CLI.

Provides:
- HAClient      : thin HTTP wrapper (reads HASS_URL + HASS_TOKEN from env)
- output_json   : pretty-print sanitised JSON
- console       : shared Rich Console
- Rich table helpers for states, services, areas, etc.
"""

from __future__ import annotations

import json
import logging
import os
import sys
from pathlib import Path
from typing import Any

import requests

from rich.console import Console
from rich.table import Table
from rich import box

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parent.parent

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------

_LOG_FILE = Path.home() / ".local" / "state" / "skills" / "homeassistant.log"

log = logging.getLogger("homeassistant")


def _setup_logging() -> None:
    """Configure file logging.

    Log level is read from HASS_LOGLEVEL (e.g. DEBUG, INFO, WARNING, ERROR).
    Defaults to ERROR. Writes to ~/.local/state/skills/homeassistant.log.
    """
    level_name = os.environ.get("HASS_LOGLEVEL", "ERROR").upper()
    level = getattr(logging, level_name, logging.ERROR)

    _LOG_FILE.parent.mkdir(parents=True, exist_ok=True)

    handler = logging.FileHandler(_LOG_FILE, encoding="utf-8")
    handler.setFormatter(logging.Formatter(
        "%(asctime)s  %(levelname)-8s  %(message)s",
        datefmt="%Y-%m-%dT%H:%M:%S",
    ))

    log.setLevel(level)
    if not log.handlers:
        log.addHandler(handler)

console = Console()

# ---------------------------------------------------------------------------
# Configuration – environment variables first, then .env fallback
# ---------------------------------------------------------------------------

_DEFAULT_CONF_DIR = Path.home() / ".config" / "skills" / "homeassistant"


def _load_config() -> tuple[str, str]:
    """Return (base_url, token).

    Uses HASS_URL and HASS_TOKEN if already set in the environment.
    Otherwise loads them from ~/.config/skills/homeassistant/.env.
    """
    url   = os.environ.get("HASS_URL", "").rstrip("/")
    token = os.environ.get("HASS_TOKEN", "").strip()

    env_file = _DEFAULT_CONF_DIR / ".env"

    if not url or not token:
        from dotenv import load_dotenv
        load_dotenv(env_file, override=False)
        url   = os.environ.get("HASS_URL", "").rstrip("/")
        token = os.environ.get("HASS_TOKEN", "").strip()

    _setup_logging()
    log.debug("Config: url=%s env_file=%s", url, env_file)

    missing: list[str] = []
    if not url:
        missing.append("HASS_URL")
    if not token:
        missing.append("HASS_TOKEN")

    if missing:
        console.print(
            f"[bold red]Missing configuration:[/] {', '.join(missing)}\n"
            f"Expected .env file at: [bold]{env_file}[/]\n"
            "Create a Long-Lived Access Token in Home Assistant under\n"
            "Profile → Long-Lived Access Tokens."
        )
        sys.exit(1)

    return url, token


# ---------------------------------------------------------------------------
# HTTP client
# ---------------------------------------------------------------------------


class HAClient:
    """
    Lightweight wrapper around the Home Assistant REST API.

    The token is stored internally and never echoed or returned to callers
    in a way that could be forwarded to an LLM.
    """

    def __init__(self) -> None:
        self._base, _token = _load_config()
        self._headers = {
            "Authorization": f"Bearer {_token}",
            "Content-Type":  "application/json",
        }

    # ── low-level ────────────────────────────────────────────────────────────

    def _url(self, path: str) -> str:
        return f"{self._base}/api{path}"

    def _request(self, method: str, path: str, **kwargs: Any) -> requests.Response:
        url = self._url(path)
        log.debug("%s %s  kwargs=%s", method, url, {k: v for k, v in kwargs.items() if k != "headers"})
        try:
            r = requests.request(
                method, url, headers=self._headers, timeout=15, **kwargs
            )
            log.debug("→ %s %s", r.status_code, r.reason)
            r.raise_for_status()
            return r
        except requests.HTTPError as exc:
            log.error("HTTP error: %s", exc)
            _http_error(exc)
        except requests.RequestException as exc:
            log.error("Network error: %s", exc)
            console.print(f"[red]Network error:[/] {exc}")
            sys.exit(1)

    def get(self, path: str, params: dict | None = None) -> Any:
        r = self._request("GET", path, params=params)
        if r.content:
            return r.json()
        return {}

    def post(self, path: str, body: dict | None = None) -> Any:
        r = self._request("POST", path, json=body or {})
        if r.content:
            return r.json()
        return {}

    @property
    def base_url(self) -> str:
        return self._base


def _http_error(exc: requests.HTTPError) -> None:
    resp = exc.response
    status = resp.status_code if resp is not None else "?"
    try:
        detail = resp.json().get("message", resp.text[:200])
    except Exception:
        detail = str(exc)
    console.print(f"[bold red]HTTP {status}:[/] {detail}")
    sys.exit(1)


# ---------------------------------------------------------------------------
# Output helpers
# ---------------------------------------------------------------------------


def output_json(data: Any) -> None:
    """Dump sanitised data as indented JSON to stdout."""
    print(json.dumps(_sanitise(data), indent=2, ensure_ascii=False))


def _sanitise(obj: Any) -> Any:
    """Recursively strip fields that look like tokens / passwords."""
    _BAD = {"token", "password", "secret", "api_key", "apikey", "access_token"}
    if isinstance(obj, dict):
        return {k: _sanitise(v) for k, v in obj.items()
                if k.lower() not in _BAD and "token" not in k.lower()}
    if isinstance(obj, list):
        return [_sanitise(i) for i in obj]
    return obj


# ---------------------------------------------------------------------------
# Rich display helpers
# ---------------------------------------------------------------------------


def states_table(states: list[dict], title: str = "Entity States") -> Table:
    """Return a Rich table for a list of entity states."""
    t = Table(title=title, box=box.ROUNDED, show_header=True,
              header_style="bold cyan", show_lines=False)
    t.add_column("Entity ID",    min_width=30, style="green")
    t.add_column("State",        min_width=12)
    t.add_column("Last Changed", min_width=20, style="dim")
    t.add_column("Attributes",   min_width=30, style="blue")

    for s in states:
        entity_id    = s.get("entity_id", "?")
        state        = s.get("state", "?")
        last_changed = (s.get("last_changed") or "")[:19].replace("T", " ")
        attrs        = s.get("attributes", {})
        friendly     = attrs.get("friendly_name", "")
        unit         = attrs.get("unit_of_measurement", "")
        attr_str     = friendly
        if unit:
            attr_str = f"{friendly} [{unit}]" if friendly else unit
        t.add_row(entity_id, state, last_changed, attr_str or "–")

    return t


def services_table(services: dict, title: str = "Services") -> Table:
    """Return a Rich table for the services registry."""
    t = Table(title=title, box=box.ROUNDED, show_header=True,
              header_style="bold cyan", show_lines=False)
    t.add_column("Domain",  min_width=20, style="green")
    t.add_column("Service", min_width=25)
    t.add_column("Description", min_width=40, style="dim")

    for domain, domain_services in sorted(services.items()):
        for svc_name, svc_data in sorted(domain_services.items()):
            desc = svc_data.get("description", "–")
            t.add_row(domain, svc_name, desc[:80])

    return t


def areas_table(areas: list[dict], title: str = "Areas") -> Table:
    """Return a Rich table for areas."""
    t = Table(title=title, box=box.ROUNDED, show_header=True,
              header_style="bold cyan", show_lines=False)
    t.add_column("Area ID",   min_width=25, style="green")
    t.add_column("Name",      min_width=25)

    for area in areas:
        t.add_row(area.get("area_id", "?"), area.get("name", "?"))

    return t


def history_table(history: list[dict], entity_id: str) -> Table:
    """Return a Rich table for state history of one entity."""
    t = Table(title=f"History: {entity_id}", box=box.ROUNDED, show_header=True,
              header_style="bold cyan", show_lines=False)
    t.add_column("State",        min_width=15)
    t.add_column("Last Changed", min_width=20, style="dim")
    t.add_column("Last Updated", min_width=20, style="dim")

    for entry in history:
        state        = entry.get("state", "?")
        last_changed = (entry.get("last_changed") or "")[:19].replace("T", " ")
        last_updated = (entry.get("last_updated") or "")[:19].replace("T", " ")
        t.add_row(state, last_changed, last_updated)

    return t


def logbook_table(entries: list[dict], title: str = "Logbook") -> Table:
    """Return a Rich table for logbook entries."""
    t = Table(title=title, box=box.ROUNDED, show_header=True,
              header_style="bold cyan", show_lines=False)
    t.add_column("When",       min_width=20, style="dim")
    t.add_column("Entity",     min_width=30, style="green")
    t.add_column("State",      min_width=12)
    t.add_column("Message",    min_width=40)

    for e in entries:
        when      = (e.get("when") or "")[:19].replace("T", " ")
        entity    = e.get("entity_id") or e.get("name") or "–"
        state     = e.get("state") or "–"
        message   = e.get("message") or "–"
        t.add_row(when, entity, state, message[:80])

    return t
