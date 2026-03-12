# Home Assistant Skill – Setup Guide

## Prerequisite: Get a Long-Lived Access Token

1. Log in to your Home Assistant instance.
2. Go to your **Profile** (click your username in the sidebar).
3. Scroll down to **Long-Lived Access Tokens**.
4. Click **"Create Token"**, give it a name, and copy the token immediately.

---

## Installation as Openclaw Skill

### 1 – Unzip the skill package

Unzip `homeassistant.skill_vN.N.N.zip` into one of:

- `~/.openclaw/skills/` — available to all agents
- `~/.openclaw/workspace/<agent>/skills/` — available to a specific agent only

### 2 – Run the setup script

```bash
cd ~/.openclaw/skills/homeassistant   # or the agent-specific path
bash setup/setup-openclaw.sh
```

The script performs the following steps:

1. **Install dependencies** — runs `uv sync --no-dev` and makes `bin/hass` executable.
2. **Check credentials** — looks for `HASS_URL` and `HASS_TOKEN` in:
   - `~/.openclaw/.env`
   - `~/.config/skills/homeassistant/.env`
3. **Set credentials** (if not found) — asks whether to set them now, and if so, which file to write to (`~/.openclaw/.env` or the default config `.env`). Existing keys in the target file are replaced.
4. **Allowlist** — offers to add `bin/hass` to the Openclaw approvals allowlist. You can restrict the entry to a specific agent name or use `*` for all agents.

---

## Installation as Claude Code Skill

### 1 – Unzip the skill package

Unzip `homeassistant.skill_vN.N.N.zip` into `~/.claude/skills/`:

```bash
unzip homeassistant.skill_vN.N.N.zip -d ~/.claude/skills/
```

### 2 – Run the setup script

```bash
cd ~/.claude/skills/homeassistant
bash setup/setup-claude.sh
```

The script performs the following steps:

1. **Install dependencies** — runs `uv sync --no-dev` and makes `bin/hass` executable.
2. **Deploy to `~/.claude/skills/homeassistant/`** — copies the skill into the Claude Code skills directory.
3. **Patch `SKILL.md` for Claude Code** — removes the `{baseDir}/` path prefix from all commands and strips Openclaw-only frontmatter fields (`licence`, `metadata`).
4. **Check credentials** — looks for `HASS_URL` and `HASS_TOKEN` in the environment and in `~/.config/skills/homeassistant/.env`.
5. **Set credentials** (if not found) — asks whether to set them now and writes `HASS_URL` and `HASS_TOKEN` to `~/.config/skills/homeassistant/.env`. Existing keys are replaced.

---

## Logging

### Log file location

```
~/.local/state/skills/homeassistant.log
```

The directory is created automatically on the first run.

### Log format

```
2024-06-01T20:15:00  ERROR     HTTP 401: Invalid token
2024-06-01T20:16:00  DEBUG     GET /api/states  kwargs={}
2024-06-01T20:16:00  DEBUG     → 200 OK
```

### Configure the log level

Set the `HASS_LOGLEVEL` environment variable before running a command.
Accepted values: `DEBUG`, `INFO`, `WARNING`, `ERROR` (default: `ERROR`).

**In the shell:**

```bash
export HASS_LOGLEVEL=DEBUG
bin/hass state list
```

**In `~/.config/skills/homeassistant/.env`:**

```bash
HASS_LOGLEVEL=DEBUG
```

### Tail the log

```bash
tail -f ~/.local/state/skills/homeassistant.log
```
