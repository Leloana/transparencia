#!/usr/bin/env bash
# Roda uma coleta (os argumentos vão direto para python3 -m acervo.coletar) e grava o log.
DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$DIR"
mkdir -p dados/logs
LOG=dados/logs/coleta.log
[ -f "$LOG" ] && [ "$(stat -c %s "$LOG")" -gt 10485760 ] && mv -f "$LOG" "$LOG.1"
export PYTHONIOENCODING=utf-8
python3 -B -m acervo.coletar "$@" >> "$LOG" 2>&1
