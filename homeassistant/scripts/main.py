"""
Home Assistant CLI – main entry point.

Usage:
    hass state list          [--domain …] [--friendly-name …]
    hass state get <entity_id>
    hass services            [--domain …]
    hass call <domain> <service>  [--entity …] [--data …]
    hass events
    hass fire <event_type>   [--data …]
    hass history <entity_id> [--start …] [--end …]
    hass logbook             [--start …] [--end …] [--entity …]
    hass config
    hass areas

All commands output JSON by default; add --text for Rich tables.
Credentials are read from HASS_URL and HASS_TOKEN environment variables
and are NEVER forwarded to any LLM.
"""

import click

# Commands will be imported as they are implemented.
# Placeholder stubs are defined below so the CLI structure is ready.


@click.group()
@click.version_option("1.0.0", prog_name="hass")
def cli() -> None:
    """
    \b
    🏠  Home Assistant CLI – control your smart home from the terminal.
    Credentials are read from HASS_URL and HASS_TOKEN env vars and never shared.
    """


# ---------------------------------------------------------------------------
# state (group)
# ---------------------------------------------------------------------------

@cli.group("state")
def state() -> None:
    """Query entity states."""


@state.command("list")
@click.option("--domain",        "-d", default=None, help="Filter by domain (e.g. light, switch, sensor).")
@click.option("--friendly-name", "-f", default=None, help="Filter by friendly_name (case-insensitive substring).")
def state_list(domain: str | None, friendly_name: str | None) -> None:
    """List entities with optional filtering.

    Output is a JSON array with entity_id, friendly_name, state, and last_changed.
    """
    import json
    from scripts.utils import HAClient
    client = HAClient()
    data: list[dict] = client.get("/states")

    if domain:
        data = [s for s in data if s.get("entity_id", "").startswith(f"{domain}.")]

    if friendly_name:
        q = friendly_name.lower()
        data = [
            s for s in data
            if q in (s.get("attributes", {}).get("friendly_name") or "").lower()
        ]

    result = [
        {
            "entity_id":    s.get("entity_id", ""),
            "friendly_name": s.get("attributes", {}).get("friendly_name", ""),
            "state":        s.get("state", ""),
            "last_changed": s.get("last_changed", ""),
        }
        for s in data
    ]

    print(json.dumps(result, indent=2, ensure_ascii=False))


@state.command("get")
@click.argument("entity_id")
def state_get(entity_id: str) -> None:
    """Get the full state of a specific entity (1:1 REST API response)."""
    from scripts.utils import HAClient, output_json
    client = HAClient()
    data = client.get(f"/states/{entity_id}")
    output_json(data)


# ---------------------------------------------------------------------------
# service (group)
# ---------------------------------------------------------------------------

@cli.group("service")
def service() -> None:
    """Query available services."""


@service.command("list")
@click.option("--domain", "-d", default=None, help="Filter by domain (e.g. light, climate).")
def service_list(domain: str | None) -> None:
    """List all available services as a flat JSON array.

    Each entry has domain, service, and description.
    """
    import json
    from scripts.utils import HAClient
    client = HAClient()
    data: list[dict] = client.get("/services")

    if domain:
        data = [entry for entry in data if entry.get("domain") == domain]

    result = [
        {
            "domain":      entry.get("domain", ""),
            "service":     svc_name,
            "description": svc_data.get("description", ""),
        }
        for entry in data
        for svc_name, svc_data in entry.get("services", {}).items()
    ]

    print(json.dumps(result, indent=2, ensure_ascii=False))


@service.command("get")
@click.argument("service_id")
def service_get(service_id: str) -> None:
    """Get details of a specific service (1:1 REST API output).

    SERVICE_ID must be in the form domain.service, e.g. light.turn_on
    """
    import json
    from scripts.utils import HAClient, console
    client = HAClient()

    if "." not in service_id:
        console.print("[red]SERVICE_ID must be in the form domain.service (e.g. light.turn_on)[/]")
        raise SystemExit(1)

    domain, svc_name = service_id.split(".", 1)
    data: list[dict] = client.get("/services")

    domain_entry = next((e for e in data if e.get("domain") == domain), None)
    if domain_entry is None:
        console.print(f"[red]Domain '{domain}' not found.[/]")
        raise SystemExit(1)

    svc_data = domain_entry.get("services", {}).get(svc_name)
    if svc_data is None:
        console.print(f"[red]Service '{svc_name}' not found in domain '{domain}'.[/]")
        raise SystemExit(1)

    result = {"domain": domain, "services": {svc_name: svc_data}}
    print(json.dumps(result, indent=2, ensure_ascii=False))


# ---------------------------------------------------------------------------
# service call
# ---------------------------------------------------------------------------

@service.command("call")
@click.argument("domain")
@click.argument("service_name")
@click.option("--entity", "-e", default=None, help="entity_id to pass as service data.")
@click.option("--data",   "-D", default=None, help='Additional JSON data, e.g. \'{"brightness": 128}\'.')
def service_call(domain: str, service_name: str, entity: str | None, data: str | None) -> None:
    """Call a Home Assistant service.

    Returns the list of affected entity states as JSON (1:1 REST API response).
    """
    import json as _json
    from scripts.utils import HAClient, output_json, console
    client = HAClient()

    body: dict = {}
    if entity:
        body["entity_id"] = entity
    if data:
        try:
            body.update(_json.loads(data))
        except _json.JSONDecodeError as exc:
            console.print(f"[red]Invalid JSON for --data:[/] {exc}")
            raise SystemExit(1)

    result = client.post(f"/services/{domain}/{service_name}", body=body)
    output_json(result)


# ---------------------------------------------------------------------------
# history
# ---------------------------------------------------------------------------

@cli.command("history")
@click.argument("entity_id")
@click.option("--start", default=None, help="Start datetime (ISO 8601), e.g. 2024-01-01T00:00:00.")
@click.option("--end",   default=None, help="End datetime (ISO 8601).")
@click.option("--text", is_flag=True, default=False, help="Display as Rich table instead of JSON.")
def history(entity_id: str, start: str | None, end: str | None, text: bool) -> None:
    """Get state history for an entity."""
    from scripts.utils import HAClient, output_json, history_table, console
    client = HAClient()

    path = "/history/period"
    if start:
        path += f"/{start}"

    params: dict = {"filter_entity_id": entity_id}
    if end:
        params["end_time"] = end

    data: list[list[dict]] = client.get(path, params=params)
    entries = data[0] if data else []

    if text:
        console.print(history_table(entries, entity_id))
    else:
        output_json(entries)


# ---------------------------------------------------------------------------
# logbook
# ---------------------------------------------------------------------------

@cli.command("logbook")
@click.option("--start",  default=None, help="Start datetime (ISO 8601).")
@click.option("--end",    default=None, help="End datetime (ISO 8601).")
@click.option("--entity", "-e", default=None, help="Filter by entity_id.")
@click.option("--text", is_flag=True, default=False, help="Display as Rich table instead of JSON.")
def logbook(start: str | None, end: str | None, entity: str | None, text: bool) -> None:
    """Get logbook entries."""
    from scripts.utils import HAClient, output_json, logbook_table, console
    client = HAClient()

    path = "/logbook"
    if start:
        path += f"/{start}"

    params: dict = {}
    if end:
        params["end_time"] = end
    if entity:
        params["entity"] = entity

    data: list[dict] = client.get(path, params=params or None)

    if text:
        console.print(logbook_table(data))
    else:
        output_json(data)


if __name__ == "__main__":
    cli()
