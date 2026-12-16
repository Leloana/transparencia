#!/usr/bin/env bash
# Deploy automático: o cron chama a cada 5 minutos. Se houver commit novo no GitHub,
# faz pull (só avanço rápido) e roda instalar.sh. Se o site não subir com o código novo,
# volta para a versão anterior e não tenta de novo aquele mesmo commit.
# Nunca apaga mudanças feitas à mão no servidor: se houver alguma, para e registra no log.
# Bloqueio (edição local, histórico divergente) fica em dados/.deploy_bloqueado e NÃO impede o mesmo commit de
# ser instalado depois que o bloqueio for resolvido. Só falha do próprio commit (merge ou instalar.sh) vai para
# dados/.deploy_falhou, que faz esperar um commit novo.
#
# Log: dados/logs/deploy.log     Forçar agora: ~/transparencia/atualizar.sh
#
# Tudo fica dentro de main() porque o próprio git pull pode reescrever este arquivo
# enquanto ele roda: o bash lê a função inteira antes de executar.
main() {
  set -uo pipefail
  local DIR; DIR="$(cd "$(dirname "$0")" && pwd)"
  cd "$DIR" || exit 1
  mkdir -p dados/logs
  local LOG=dados/logs/deploy.log
  log() { echo "$(date '+%F %T') $*" >> "$LOG"; }
  [ -f "$LOG" ] && [ "$(stat -c %s "$LOG")" -gt 5242880 ] && mv -f "$LOG" "$LOG.1"

  exec 9>dados/deploy.lock
  # instalar.sh é chamado com 9>&- para o site iniciado por ele não herdar esta trava.
  if ! flock -n 9; then
    log "ocupado: a trava dados/deploy.lock está presa (deploy em andamento ou processo travado: veja 'fuser -v dados/deploy.lock')."
    exit 0
  fi

  export GIT_TERMINAL_PROMPT=0
  local RAMO; RAMO="$(git rev-parse --abbrev-ref HEAD)"
  if ! git fetch -q origin "$RAMO" 2>>"$LOG"; then
    log "ERRO: não consegui buscar o GitHub (rede ou login do gh)."; exit 1
  fi

  local ATUAL REMOTO ULTIMO FALHOU
  ATUAL="$(git rev-parse HEAD)"
  REMOTO="$(git rev-parse "origin/$RAMO")"
  ULTIMO="$(cat dados/.deploy_ok 2>/dev/null || true)"
  FALHOU="$(cat dados/.deploy_falhou 2>/dev/null || true)"

  # Nada novo e a versão atual já foi instalada com sucesso: sai em silêncio.
  [ "$ATUAL" = "$REMOTO" ] && [ "$ULTIMO" = "$ATUAL" ] && exit 0
  # Este commit já falhou antes: espera um commit novo (o aviso já está no log).
  [ "$REMOTO" = "$FALHOU" ] && exit 0

  if [ -n "$(git status --porcelain --untracked-files=no)" ]; then
    # Loga uma vez por commit, para não encher o log a cada 5 minutos.
    if [ "$(cat dados/.deploy_bloqueado 2>/dev/null || true)" != "$REMOTO" ]; then
      log "PARADO: há arquivos alterados à mão no servidor. Veja com 'git status' e desfaça ou faça commit:"
      git status --short --untracked-files=no >> "$LOG"
      echo "$REMOTO" > dados/.deploy_bloqueado
    fi
    exit 1
  fi
  if ! git merge-base --is-ancestor HEAD "origin/$RAMO"; then
    if [ "$(cat dados/.deploy_bloqueado 2>/dev/null || true)" != "$REMOTO" ]; then
      log "PARADO: o servidor tem commits que não estão no GitHub (histórico divergiu). Resolva à mão."
      echo "$REMOTO" > dados/.deploy_bloqueado
    fi
    exit 1
  fi
  rm -f dados/.deploy_bloqueado

  log "atualizando ${ATUAL:0:7} -> ${REMOTO:0:7}"
  git log --oneline "$ATUAL..$REMOTO" >> "$LOG"
  if ! git merge -q --ff-only "origin/$RAMO" >> "$LOG" 2>&1; then
    log "ERRO: git merge falhou."; echo "$REMOTO" > dados/.deploy_falhou; exit 1
  fi

  if bash instalar.sh 9>&- >> "$LOG" 2>&1; then
    git rev-parse HEAD > dados/.deploy_ok
    rm -f dados/.deploy_falhou
    log "ok: no ar ${REMOTO:0:7}"
    exit 0
  fi

  log "ERRO: instalar.sh falhou com ${REMOTO:0:7}. Voltando para ${ATUAL:0:7}."
  echo "$REMOTO" > dados/.deploy_falhou
  git reset -q --hard "$ATUAL" >> "$LOG" 2>&1
  if bash instalar.sh 9>&- >> "$LOG" 2>&1; then
    log "voltou para ${ATUAL:0:7}. Corrija e envie um commit novo."
  else
    log "ERRO GRAVE: nem a versão anterior subiu. Veja dados/logs/servidor.log."
  fi
  exit 1
}
main "$@"
