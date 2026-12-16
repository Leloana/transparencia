#!/usr/bin/env bash
# Sobe o site/API se não estiver rodando. O cron chama a cada 5 minutos (vigia) e no boot.
DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$DIR"
PORTA="${ACERVO_PORTA:-8430}"
mkdir -p dados/logs
pgrep -f "acervo.servidor" >/dev/null && exit 0
LOG=dados/logs/servidor.log
[ -f "$LOG" ] && [ "$(stat -c %s "$LOG")" -gt 10485760 ] && mv -f "$LOG" "$LOG.1"
export PYTHONIOENCODING=utf-8
nohup python3 -B -m acervo.servidor --host 0.0.0.0 --porta "$PORTA" >> "$LOG" 2>&1 &
