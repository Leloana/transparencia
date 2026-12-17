#!/usr/bin/env bash
# Gera o banco público (dados/publico/acervo-publico.sqlite e .gz) a partir do acervo e grava o log.
# Só lê o acervo; o arquivo novo substitui o anterior de uma vez. Rodado pelo cron depois das coletas do dia.
DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$DIR"
mkdir -p dados/logs
LOG=dados/logs/publico.log
[ -f "$LOG" ] && [ "$(stat -c %s "$LOG")" -gt 10485760 ] && mv -f "$LOG" "$LOG.1"
export PYTHONIOENCODING=utf-8
# Um único escritor, inclusive se o cron coincidir com o deploy.
exec 8>dados/publicar.lock
flock 8 || exit 1
python3 -B -m acervo.publico "$@" >> "$LOG" 2>&1
