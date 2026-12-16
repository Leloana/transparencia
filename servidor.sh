#!/usr/bin/env bash
# Sobe o site/API se não estiver rodando. O cron chama a cada 5 minutos (vigia) e no boot.
DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$DIR"
PORTA="${ACERVO_PORTA:-8430}"
mkdir -p dados/logs
LOG=dados/logs/servidor.log
if pgrep -f "acervo.servidor" >/dev/null; then
  # Processo vivo mas que não atende (travado) é reiniciado. Ocupado (503) conta como vivo.
  python3 -B -m acervo.checar_site --vivo --base "http://127.0.0.1:$PORTA" --tentativas 3 --intervalo 10 --timeout 20 \
    >/dev/null 2>&1 && exit 0
  echo "$(date '+%F %T') vigia: o processo existe mas o site não respondeu; reiniciando." >> "$LOG"
  pkill -f "acervo.servidor" 2>/dev/null || true
  sleep 2
fi
[ -f "$LOG" ] && [ "$(stat -c %s "$LOG")" -gt 10485760 ] && mv -f "$LOG" "$LOG.1"
export PYTHONIOENCODING=utf-8
nohup python3 -B -m acervo.servidor --host 0.0.0.0 --porta "$PORTA" >> "$LOG" 2>&1 &
