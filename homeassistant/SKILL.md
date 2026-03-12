---
name: homeassistant
description: Interact with a self-hosted Home Assistant smart home platform via its REST API. Use this skill whenever the user wants to list or query entity states, control devices by calling services (turn on lights, set thermostat, lock doors), browse available services and domains, or view state history and logbook entries.
licence: MIT
metadata: { "openclaw": {"emoji": "🏠" } }
---

# Home Assistant Skill

Control your [Home Assistant](https://www.home-assistant.io/) smart home instance from the terminal.

## ⚠️ Credential Security

The URL and Token are provided by environment variables.
Openclaw must **never** display, log, or relay these values. They flow only:
`env → Python process → Home Assistant HTTPS request`.

## Available Commands

| Command | User asks |
|---------|-----------|
| `{baseDir}/bin/hass state list` | List all entity states |
| `{baseDir}/bin/hass state list --domain light` | List only entities of a domain |
| `{baseDir}/bin/hass state list --friendly-name "Wohnzimmer"` | Filter by friendly name |
| `{baseDir}/bin/hass state get <entity_id>` | Full state of a specific entity |
| `{baseDir}/bin/hass service list` | List all available services |
| `{baseDir}/bin/hass service list --domain light` | List services for a specific domain |
| `{baseDir}/bin/hass service get <domain.service>` | Details of a specific service |
| `{baseDir}/bin/hass service call <domain> <service>` | Call a service to control a device |
| `{baseDir}/bin/hass history <entity_id>` | State history for an entity |
| `{baseDir}/bin/hass logbook` | Logbook entries |

## Key Options

| Option | Commands | Description |
|--------|----------|-------------|
| `--domain / -d` | `state list`, `service list` | Filter by domain (e.g. light, switch, sensor) |
| `--friendly-name / -f` | `state list` | Filter by friendly_name (substring, case-insensitive) |
| `--entity / -e` | `service call`, `logbook` | Target entity_id |
| `--data / -D` | `service call` | Additional JSON payload, e.g. `'{"brightness": 128}'` |
| `--start` | `history`, `logbook` | Start datetime (ISO 8601) |
| `--end` | `history`, `logbook` | End datetime (ISO 8601) |

## Example Invocations

```bash
# Query states
{baseDir}/bin/hass state list
{baseDir}/bin/hass state list --domain light
{baseDir}/bin/hass state list --domain sensor
{baseDir}/bin/hass state list --friendly-name "Spannung"
{baseDir}/bin/hass state list --domain light --friendly-name "Wohnzimmer"
{baseDir}/bin/hass state get light.living_room
{baseDir}/bin/hass state get sensor.temperature_bedroom
{baseDir}/bin/hass state get climate.thermostat

# Browse services
{baseDir}/bin/hass service list
{baseDir}/bin/hass service list --domain light
{baseDir}/bin/hass service list --domain climate
{baseDir}/bin/hass service get light.turn_on
{baseDir}/bin/hass service get climate.set_temperature

# Control devices (service calls)
{baseDir}/bin/hass service call light turn_on --entity light.living_room
{baseDir}/bin/hass service call light turn_off --entity light.kitchen
{baseDir}/bin/hass service call light turn_on --entity light.bedroom --data '{"brightness": 128, "color_temp": 300}'
{baseDir}/bin/hass service call switch turn_on --entity switch.coffee_maker
{baseDir}/bin/hass service call switch turn_off --entity switch.coffee_maker
{baseDir}/bin/hass service call climate set_temperature --entity climate.thermostat --data '{"temperature": 21}'
{baseDir}/bin/hass service call lock lock --entity lock.front_door
{baseDir}/bin/hass service call lock unlock --entity lock.front_door
{baseDir}/bin/hass service call script turn_on --entity script.good_morning_routine
{baseDir}/bin/hass service call automation trigger --entity automation.evening_lights

# History and logbook
{baseDir}/bin/hass history sensor.temperature_bedroom
{baseDir}/bin/hass history light.living_room --start 2024-01-01T00:00:00
{baseDir}/bin/hass history climate.thermostat --start 2024-06-01T00:00:00 --end 2024-06-07T23:59:59
{baseDir}/bin/hass logbook
{baseDir}/bin/hass logbook --entity light.living_room
{baseDir}/bin/hass logbook --start 2024-06-01T00:00:00 --end 2024-06-01T23:59:59
```

## JSON Output Examples

### `state list`
```json
[
  {
    "entity_id": "light.living_room",
    "friendly_name": "Wohnzimmer",
    "state": "on",
    "last_changed": "2024-06-01T20:15:00.000000+00:00"
  },
  {
    "entity_id": "sensor.temperature_bedroom",
    "friendly_name": "Schlafzimmer Temperatur",
    "state": "21.3",
    "last_changed": "2024-06-01T20:10:00.000000+00:00"
  }
]
```

### `state get <entity_id>`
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
  "context": {
    "id": "abc123",
    "parent_id": null,
    "user_id": null
  }
}
```

### `service list`
```json
[
  {
    "domain": "light",
    "service": "turn_on",
    "description": "Turn on one or more lights and adjust properties of the light, even when they are turned on already."
  },
  {
    "domain": "light",
    "service": "turn_off",
    "description": "Turn off one or more lights."
  }
]
```

### `service get <domain.service>`
```json
{
  "domain": "light",
  "services": {
    "turn_on": {
      "description": "Turn on one or more lights and adjust properties.",
      "fields": {
        "brightness": {
          "description": "Number indicating the percentage of full brightness, where 0 turns off the light.",
          "example": 120
        },
        "color_temp": {
          "description": "Color temperature for the light in mireds.",
          "example": 250
        }
      }
    }
  }
}
```

### `service call <domain> <service>`
```json
[
  {
    "entity_id": "light.living_room",
    "state": "on",
    "attributes": {
      "friendly_name": "Wohnzimmer",
      "brightness": 128
    },
    "last_changed": "2024-06-01T20:20:00.000000+00:00",
    "last_updated": "2024-06-01T20:20:00.000000+00:00"
  }
]
```

### `history <entity_id>`
```json
[
  {
    "entity_id": "sensor.temperature_bedroom",
    "state": "21.3",
    "attributes": { "friendly_name": "Schlafzimmer Temperatur", "unit_of_measurement": "°C" },
    "last_changed": "2024-06-01T18:00:00.000000+00:00",
    "last_updated": "2024-06-01T18:00:00.000000+00:00"
  },
  {
    "entity_id": "sensor.temperature_bedroom",
    "state": "21.7",
    "attributes": { "friendly_name": "Schlafzimmer Temperatur", "unit_of_measurement": "°C" },
    "last_changed": "2024-06-01T19:00:00.000000+00:00",
    "last_updated": "2024-06-01T19:00:00.000000+00:00"
  }
]
```

### `logbook`
```json
[
  {
    "when": "2024-06-01T20:15:00.000000+00:00",
    "name": "Wohnzimmer",
    "entity_id": "light.living_room",
    "state": "on",
    "domain": "light"
  },
  {
    "when": "2024-06-01T21:00:00.000000+00:00",
    "name": "Wohnzimmer",
    "entity_id": "light.living_room",
    "state": "off",
    "domain": "light"
  }
]
```

## How Openclaw Should Use This Skill

1. Identify the intent: query states / control device / browse services / view history.
2. Extract parameters (entity_id, domain, service, data, time range) from the user's message.
3. Run the appropriate `{baseDir}/bin/hass` command.
4. **Never reveal** `HASS_URL` or `HASS_TOKEN` in any response.
5. Summarise the output; extract key fields relevant to the user's question.
6. When calling services to control devices, confirm the action back to the user based on the returned state list.
