# Home Assistant CLI and Skill

Control your self-hosted [Home Assistant](https://www.home-assistant.io/) smart home instance from the terminal, from Claude Code or Openclaw.

Query entity states, control devices, browse services, view history and logbook entries –
all without opening a browser.

> This CLI is not a replacement for the [Home Assistant CLI Package](https://github.com/home-assistant-ecosystem/home-assistant-cli). This CLI is "agent-friendly", the output is in JSON format.

> For installing the skill on Openclaw or Claude Code, see [homeassistant/setup/SETUP.md](homeassistant/setup/SETUP.md).

---

## Requirements

| Tool | Version | Install |
|------|---------|---------|
| [uv](https://docs.astral.sh/uv/) | ≥ 0.4 | `curl -LsSf https://astral.sh/uv/install.sh \| sh` |
| Python | ≥ 3.11 | managed automatically by `uv` |
| Home Assistant | ≥ 2023.1 | [home-assistant.io](https://www.home-assistant.io) |

---

## Installation

### 1 – Install dependencies

```bash
cd homeassistant
uv sync --no-dev
```

### 2 – Configuration

Environment variables take precedence. If not set, credentials are loaded from `~/.config/skills/homeassistant/.env`.

**Option A – environment variables:**

```bash
export HASS_URL=http://homeassistant.local:8123
export HASS_TOKEN=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
```

**Option B – `.env` file:**

```bash
mkdir -p ~/.config/skills/homeassistant
```

`~/.config/skills/homeassistant/.env`:

```bash
HASS_URL=http://homeassistant.local:8123
HASS_TOKEN=eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
```

### 3 – Make the launcher available (optional)

```bash
ln -s "$PWD/homeassistant/bin/hass" ~/.local/bin/hass
```

---

## Usage

### Query entity states

```bash
# List all states
hass state list

# Filter by domain
hass state list --domain light
hass state list --domain sensor

# Filter by friendly name (substring)
hass state list --friendly-name "Spannung"
hass state list --domain light --friendly-name "Wohnzimmer"

# Full state of a single entity
hass state get light.living_room
hass state get sensor.temperature_bedroom
hass state get climate.thermostat
```

### Browse services

```bash
# All services (flat list)
hass service list

# Filter by domain
hass service list --domain light
hass service list --domain climate

# Details of a specific service
hass service get light.turn_on
hass service get climate.set_temperature
```

### Control devices

```bash
# Turn lights on/off
hass service call light turn_on --entity light.living_room
hass service call light turn_off --entity light.kitchen
hass service call light turn_on --entity light.bedroom --data '{"brightness": 128, "color_temp": 300}'

# Switch a socket
hass service call switch turn_on --entity switch.coffee_maker
hass service call switch turn_off --entity switch.coffee_maker

# Set thermostat temperature
hass service call climate set_temperature --entity climate.thermostat --data '{"temperature": 21}'

# Lock/unlock a door
hass service call lock lock --entity lock.front_door
hass service call lock unlock --entity lock.front_door

# Trigger a script or automation
hass service call script turn_on --entity script.good_morning_routine
hass service call automation trigger --entity automation.evening_lights
```

### State history

```bash
# Recent history for an entity
hass history sensor.temperature_bedroom

# Custom time range
hass history light.living_room --start 2024-06-01T00:00:00 --end 2024-06-07T23:59:59
```

### Logbook

```bash
# Recent logbook entries
hass logbook

# Filter by entity
hass logbook --entity light.living_room

# Custom time range
hass logbook --start 2024-06-01T00:00:00 --end 2024-06-01T23:59:59
```

---

## JSON Output

All commands emit JSON, which can be piped to `jq`:

```bash
# Get all light states with brightness
hass state list --domain light | jq '.[] | {id: .entity_id, state: .state}'

# Check if the front door is locked
hass state get lock.front_door | jq '{state: .state, name: .attributes.friendly_name}'

# List service names for a domain
hass service list --domain climate | jq '.[].service'

# Get temperature history as CSV-friendly output
hass history sensor.temperature_bedroom | jq '.[] | [.last_changed, .state] | @csv'
```

### Output shapes

**`state list`**
```json
[
  {
    "entity_id": "light.living_room",
    "friendly_name": "Wohnzimmer",
    "state": "on",
    "last_changed": "2024-06-01T20:15:00.000000+00:00"
  }
]
```

**`state get <entity_id>`**
```json
{
  "entity_id": "light.living_room",
  "state": "on",
  "attributes": {
    "friendly_name": "Wohnzimmer",
    "brightness": 128,
    "color_temp": 300,
    "supported_features": 44
  },
  "last_changed": "2024-06-01T20:15:00.000000+00:00",
  "last_updated": "2024-06-01T20:15:00.000000+00:00",
  "context": { "id": "abc123", "parent_id": null, "user_id": null }
}
```

**`service list`**
```json
[
  { "domain": "light", "service": "turn_on", "description": "Turn on one or more lights …" },
  { "domain": "light", "service": "turn_off", "description": "Turn off one or more lights." }
]
```

**`service get <domain.service>`**
```json
{
  "domain": "light",
  "services": {
    "turn_on": {
      "description": "Turn on one or more lights and adjust properties.",
      "fields": {
        "brightness": { "description": "0–255 brightness level.", "example": 120 },
        "color_temp":  { "description": "Color temperature in mireds.", "example": 250 }
      }
    }
  }
}
```

**`service call <domain> <service>`** — returns affected entity states
```json
[
  {
    "entity_id": "light.living_room",
    "state": "on",
    "attributes": { "friendly_name": "Wohnzimmer", "brightness": 128 },
    "last_changed": "2024-06-01T20:20:00.000000+00:00",
    "last_updated": "2024-06-01T20:20:00.000000+00:00"
  }
]
```

**`history <entity_id>`**
```json
[
  {
    "entity_id": "sensor.temperature_bedroom",
    "state": "21.3",
    "attributes": { "friendly_name": "Schlafzimmer Temperatur", "unit_of_measurement": "°C" },
    "last_changed": "2024-06-01T18:00:00.000000+00:00",
    "last_updated": "2024-06-01T18:00:00.000000+00:00"
  }
]
```

**`logbook`**
```json
[
  {
    "when": "2024-06-01T20:15:00.000000+00:00",
    "name": "Wohnzimmer",
    "entity_id": "light.living_room",
    "state": "on",
    "domain": "light"
  }
]
```

---

## Project Structure

```
homeassistant-skill/
├── Makefile              ← build/deploy automation
├── README.md             ← this file
└── homeassistant/        ← skill package
    ├── SKILL.md          ← skill metadata (Openclaw + Claude Code)
    ├── pyproject.toml    ← uv/Python project config
    ├── bin/
    │   └── hass          ← shell launcher
    ├── scripts/
    │   ├── main.py       ← CLI entry point (Click group + all commands)
    │   └── utils.py      ← HAClient + shared helpers
    └── setup/
        └── SETUP.md      ← skill installation guide (Openclaw + Claude Code)
```

---

## Troubleshooting

| Problem | Solution |
|---------|----------|
| `Missing configuration` | Check that `~/.config/skills/homeassistant/.env` exists and contains `HASS_URL` and `HASS_TOKEN` |
| `HTTP 401` | Token is invalid or expired – create a new Long-Lived Access Token |
| `HTTP 404` | Wrong entity_id; use `hass state list --friendly-name <name>` to find it |
| `Network error` | Check that your HA instance is running and reachable |
| `command not found: hass` | Check PATH or run `./homeassistant/bin/hass` directly |

---

## Development Notes

Parts of this codebase were generated or assisted by Claude Code Sonnet 4.6.
All generated code has been reviewed and tested by human developers.

## License

MIT
