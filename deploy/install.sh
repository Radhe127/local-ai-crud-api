#!/usr/bin/env bash
# Install the API as a user-level systemd service (auto-restart + journalctl logs).
set -euo pipefail

APP_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
UNIT_DIR="${HOME}/.config/systemd/user"

cd "$APP_DIR"
python3 -m venv .venv
.venv/bin/pip install --upgrade pip -q
.venv/bin/pip install -r requirements.txt -q
mkdir -p data

mkdir -p "$UNIT_DIR"
sed "s|@APP_DIR@|$APP_DIR|g" deploy/local-ai-crud-api.service > "$UNIT_DIR/local-ai-crud-api.service"
systemctl --user daemon-reload
systemctl --user enable --now local-ai-crud-api.service

echo "Service installed. Check with: systemctl --user status local-ai-crud-api"
echo "Logs: journalctl --user -u local-ai-crud-api -f"
