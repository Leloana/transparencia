"""Banco SQLite do acervo e a cadeia de auditoria.

Tabelas:
  registros   estado atual de cada item (uma linha por fonte+chave), inclusive os removidos na origem
  versoes     cada versão distinta de um item, endereçada pelo SHA-256 do JSON canônico
  eventos     o que mudou em cada execução: novo, alterado, removido, reaparecido
  execucoes   uma linha por coleta, encadeada pelo hash da anterior (como um livro-razão)

Para conferir a cadeia: python3 -m acervo.coletar --verificar  (ou GET /api/auditoria/verificar)
"""
import hashlib
import json
import os
import sqlite3
from pathlib import Path

PASTA_DADOS = Path(os.environ.get("ACERVO_DADOS", Path(__file__).resolve().parent.parent / "dados"))
ARQUIVO_BANCO = PASTA_DADOS / "acervo.db"
HASH_ZERO = "0" * 64

ESQUEMA = """
CREATE TABLE IF NOT EXISTS execucoes(
  id INTEGER PRIMARY KEY,
  fonte TEXT NOT NULL,
  escopos TEXT NOT NULL,
  inicio TEXT NOT NULL,
  fim TEXT NOT NULL,
  status TEXT NOT NULL,
  lidos INTEGER NOT NULL DEFAULT 0,
  novos INTEGER NOT NULL DEFAULT 0,
  alterados INTEGER NOT NULL DEFAULT 0,
  removidos INTEGER NOT NULL DEFAULT 0,
  reaparecidos INTEGER NOT NULL DEFAULT 0,
  mensagem TEXT,
  brutos TEXT NOT NULL DEFAULT '[]',
  hash_eventos TEXT NOT NULL,
  hash_anterior TEXT NOT NULL,
  hash TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS versoes(hash TEXT PRIMARY KEY, dados TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS registros(
  id INTEGER PRIMARY KEY,
  fonte TEXT NOT NULL,
  chave TEXT NOT NULL,
  escopo TEXT NOT NULL,
  hash TEXT NOT NULL REFERENCES versoes(hash),
  data TEXT, valor REAL, orgao TEXT, pessoa TEXT, titulo TEXT,
  busca TEXT NOT NULL,
  primeira_execucao INTEGER NOT NULL,
  ultima_execucao INTEGER NOT NULL,
  alterado_em TEXT NOT NULL,
  removido INTEGER NOT NULL DEFAULT 0,
  UNIQUE(fonte, chave)
);
CREATE INDEX IF NOT EXISTS ix_reg_fonte_data ON registros(fonte, data);
CREATE INDEX IF NOT EXISTS ix_reg_fonte_escopo ON registros(fonte, escopo);
CREATE TABLE IF NOT EXISTS eventos(
  id INTEGER PRIMARY KEY,
  execucao_id INTEGER NOT NULL REFERENCES execucoes(id),
  registro_id INTEGER NOT NULL REFERENCES registros(id),
  tipo TEXT NOT NULL,
  hash_antes TEXT,
  hash_depois TEXT
);
CREATE INDEX IF NOT EXISTS ix_ev_exec ON eventos(execucao_id);
CREATE INDEX IF NOT EXISTS ix_ev_reg ON eventos(registro_id);
"""


def conectar(somente_leitura=False):
    PASTA_DADOS.mkdir(parents=True, exist_ok=True)
    if somente_leitura and ARQUIVO_BANCO.exists():
        con = sqlite3.connect(ARQUIVO_BANCO, timeout=30, check_same_thread=False)
        con.execute("PRAGMA query_only=ON")
    else:
        con = sqlite3.connect(ARQUIVO_BANCO, timeout=60, check_same_thread=False)
        con.execute("PRAGMA journal_mode=WAL")
        con.executescript(ESQUEMA)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys=ON")
    return con


def canonico(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def sha256(texto):
    if isinstance(texto, str):
        texto = texto.encode("utf-8")
    return hashlib.sha256(texto).hexdigest()


def hash_eventos(con, execucao_id):
    """Resumo de todos os eventos de uma execução, em ordem fixa."""
    h = hashlib.sha256()
    for e in con.execute(
            "SELECT r.fonte, r.chave, e.tipo, e.hash_antes, e.hash_depois FROM eventos e "
            "JOIN registros r ON r.id = e.registro_id WHERE e.execucao_id = ? ORDER BY e.id", (execucao_id,)):
        h.update(canonico(list(e)).encode("utf-8") + b"\n")
    return h.hexdigest()


CAMPOS_SELADOS = ("id", "fonte", "escopos", "inicio", "fim", "status", "lidos", "novos", "alterados",
                  "removidos", "reaparecidos", "mensagem", "brutos", "hash_eventos", "hash_anterior")


def selo(linha):
    """Hash de uma execução: cobre todos os campos e o hash da anterior."""
    return sha256(canonico({k: linha[k] for k in CAMPOS_SELADOS}))


def verificar_cadeia(con, conferir_brutos=True):
    """Recalcula a cadeia inteira. Devolve dict com ok, total e a lista de problemas."""
    problemas, anterior, total = [], HASH_ZERO, 0
    for ex in con.execute("SELECT * FROM execucoes ORDER BY id"):
        total += 1
        if ex["hash_anterior"] != anterior:
            problemas.append(f"execução {ex['id']}: hash_anterior não bate com a execução anterior")
        he = hash_eventos(con, ex["id"])
        if he != ex["hash_eventos"]:
            problemas.append(f"execução {ex['id']}: os eventos foram alterados depois do registro")
        if selo(ex) != ex["hash"]:
            problemas.append(f"execução {ex['id']}: o selo (hash) não confere com o conteúdo")
        if conferir_brutos:
            for b in json.loads(ex["brutos"]):
                arq = PASTA_DADOS / b["arquivo"]
                if not arq.exists():
                    problemas.append(f"execução {ex['id']}: arquivo bruto ausente {b['arquivo']}")
                elif sha256(arq.read_bytes()) != b["sha256"]:
                    problemas.append(f"execução {ex['id']}: arquivo bruto modificado {b['arquivo']}")
        anterior = ex["hash"]
    for r in con.execute("SELECT v.hash, v.dados FROM versoes v"):
        if sha256(r["dados"]) != r["hash"]:
            problemas.append(f"versão {r['hash'][:12]}: conteúdo não confere com o hash")
    return {"ok": not problemas, "execucoes_conferidas": total, "ultimo_hash": anterior, "problemas": problemas}
