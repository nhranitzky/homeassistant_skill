#!/bin/bash
set -euo pipefail

SKILL_DIR="$(cd "$(dirname "$0")/.." && pwd)"
DEFAULT_ENV="$HOME/.config/skills/homeassistant/.env"

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

read_var() {
    local file="$1" var="$2"
    [[ -f "$file" ]] && grep -E "^${var}=" "$file" | cut -d= -f2- | tr -d '"' || true
}

ask() {
    local prompt="$1"
    while true; do
        read -rp "$prompt [y/n]: " answer
        case "$answer" in
            [Yy]*) return 0 ;;
            [Nn]*) return 1 ;;
            *) echo "Please answer y or n." ;;
        esac
    done
}

# ---------------------------------------------------------------------------
# Install dependencies
# ---------------------------------------------------------------------------

echo ""
echo "==> Installing dependencies..."
(cd "$SKILL_DIR" && uv sync --no-dev)
chmod +x "$SKILL_DIR/bin/hass"
echo "    Done."

# ---------------------------------------------------------------------------
# Patch SKILL.md for Claude Code
# ---------------------------------------------------------------------------

SKILL_MD="$SKILL_DIR/SKILL.md"
if [[ -f "$SKILL_MD" ]]; then
    sed -i '' \
        -e 's|{baseDir}/||g' \
        -e '/^licence:/d' \
        -e '/^metadata:/d' \
        "$SKILL_MD" 2>/dev/null || \
    sed -i \
        -e 's|{baseDir}/||g' \
        -e '/^licence:/d' \
        -e '/^metadata:/d' \
        "$SKILL_MD"
    echo "    SKILL.md patched for Claude Code."
fi
echo "    Done."

# ---------------------------------------------------------------------------
# Credential check
# ---------------------------------------------------------------------------

echo ""
echo "==> Checking credentials (HASS_URL, HASS_TOKEN)..."

HASS_URL_VAL="${HASS_URL:-}"
HASS_TOKEN_VAL="${HASS_TOKEN:-}"

if [[ -z "$HASS_URL_VAL" ]];   then HASS_URL_VAL=$(read_var   "$DEFAULT_ENV" "HASS_URL");   fi
if [[ -z "$HASS_TOKEN_VAL" ]]; then HASS_TOKEN_VAL=$(read_var "$DEFAULT_ENV" "HASS_TOKEN"); fi

if [[ -n "$HASS_URL_VAL" && -n "$HASS_TOKEN_VAL" ]]; then
    echo "    Credentials found – skipping credential setup."
else
    echo "    Credentials not found."
    if ask "    Do you want to set HASS_URL and HASS_TOKEN now?"; then

        read -rp "    HASS_URL (e.g. http://homeassistant.local:8123): " HASS_URL_INPUT
        read -rp "    HASS_TOKEN: " HASS_TOKEN_INPUT

        mkdir -p "$(dirname "$DEFAULT_ENV")"
        if [[ -f "$DEFAULT_ENV" ]]; then
            sed -i '' -e '/^HASS_URL=/d' -e '/^HASS_TOKEN=/d' "$DEFAULT_ENV" 2>/dev/null || \
            sed -i    -e '/^HASS_URL=/d' -e '/^HASS_TOKEN=/d' "$DEFAULT_ENV"
        fi
        {
            echo "HASS_URL=${HASS_URL_INPUT}"
            echo "HASS_TOKEN=${HASS_TOKEN_INPUT}"
        } >> "$DEFAULT_ENV"

        echo "    Credentials written to $DEFAULT_ENV"
    else
        echo "    Skipping credential setup."
    fi
fi

echo ""
echo "==> Setup complete."
