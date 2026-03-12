#!/bin/bash
set -euo pipefail

OPENCLAW_ENV="$HOME/.openclaw/.env"
DEFAULT_ENV="$HOME/.config/skills/homeassistant/.env"

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

read_var() {
    local file="$1" var="$2"
    [[ -f "$file" ]] && grep -E "^${var}=" "$file" | cut -d= -f2- | tr -d '"' || true
}

ask() {
    # ask <prompt> → returns 0 (yes) or 1 (no)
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
uv sync --no-dev
chmod +x bin/hass
echo "    Done."

# ---------------------------------------------------------------------------
# Credential check
# ---------------------------------------------------------------------------

echo ""
echo "==> Checking credentials (HASS_URL, HASS_TOKEN)..."

HASS_URL_VAL="${HASS_URL:-}"
HASS_TOKEN_VAL="${HASS_TOKEN:-}"

# Check ~/.openclaw/.env first, then default config .env
if [[ -z "$HASS_URL_VAL" ]]; then
    HASS_URL_VAL=$(read_var "$OPENCLAW_ENV"  "HASS_URL")
fi
if [[ -z "$HASS_URL_VAL" ]]; then
    HASS_URL_VAL=$(read_var "$DEFAULT_ENV" "HASS_URL")
fi

if [[ -z "$HASS_TOKEN_VAL" ]]; then
    HASS_TOKEN_VAL=$(read_var "$OPENCLAW_ENV"  "HASS_TOKEN")
fi
if [[ -z "$HASS_TOKEN_VAL" ]]; then
    HASS_TOKEN_VAL=$(read_var "$DEFAULT_ENV" "HASS_TOKEN")
fi

if [[ -n "$HASS_URL_VAL" && -n "$HASS_TOKEN_VAL" ]]; then
    echo "    Credentials found – skipping credential setup."
else
    echo "    Credentials not found."
    if ask "    Do you want to set HASS_URL and HASS_TOKEN now?"; then

        echo ""
        echo "    Where should the credentials be stored?"
        echo "      1) ~/.openclaw/.env"
        echo "      2) ~/.config/skills/homeassistant/.env (default config)"
        while true; do
            read -rp "    Choice [1/2]: " choice
            case "$choice" in
                1) TARGET_ENV="$OPENCLAW_ENV";  break ;;
                2) TARGET_ENV="$DEFAULT_ENV";   break ;;
                *) echo "    Please enter 1 or 2." ;;
            esac
        done

        read -rp "    HASS_URL (e.g. http://homeassistant.local:8123): " HASS_URL_INPUT
        read -rp "    HASS_TOKEN: " HASS_TOKEN_INPUT

        mkdir -p "$(dirname "$TARGET_ENV")"
        # Remove existing entries for these keys, then append
        if [[ -f "$TARGET_ENV" ]]; then
            sed -i '' -e '/^HASS_URL=/d' -e '/^HASS_TOKEN=/d' "$TARGET_ENV" 2>/dev/null || \
            sed -i    -e '/^HASS_URL=/d' -e '/^HASS_TOKEN=/d' "$TARGET_ENV"
        fi
        {
            echo "HASS_URL=${HASS_URL_INPUT}"
            echo "HASS_TOKEN=${HASS_TOKEN_INPUT}"
        } >> "$TARGET_ENV"

        echo "    Credentials written to $TARGET_ENV"
    else
        echo "    Skipping credential setup."
    fi
fi

# ---------------------------------------------------------------------------
# Allowlist
# ---------------------------------------------------------------------------

echo ""
if ask "==> Add bin/hass to the Openclaw approvals allowlist?"; then

    echo ""
    echo "    For which agent should the allowlist entry apply?"
    read -rp "    Agent name (or * for all agents): " AGENT_INPUT
    AGENT="${AGENT_INPUT:-*}"

    openclaw approvals allowlist add --agent "$AGENT" "**/homeassistant/bin/hass"
    echo "    Allowlist entry added for agent: $AGENT"
else
    echo "    Skipping allowlist setup."
fi

echo ""
echo "==> Setup complete."
