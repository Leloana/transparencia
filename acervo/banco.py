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


# Colunas de registros copiadas do JSON da versão: são as que os painéis somam e filtram.
COLUNAS_MATERIALIZADAS = ("data", "valor", "orgao", "pessoa", "titulo")
MAX_PROBLEMAS = 200


def _mesmo_valor(coluna, no_banco, na_versao):
    """Compara a coluna materializada com o campo do JSON, aceitando a conversão de tipo do SQLite
    (REAL guarda 5 como 5.0 e '5' como 5.0; TEXT guarda 5 como '5')."""
    if no_banco is None or na_versao is None:
        return no_banco is None and na_versao is None
    if no_banco == na_versao:
        return True
    if coluna == "valor":
        try:
            return float(no_banco) == float(na_versao)
        except (TypeError, ValueError):
            return False
    return str(no_banco) == str(na_versao)


def verificar_estado(con):
    """Confere se o estado atual (tabela registros, que o site e os painéis leem) é exatamente o que os
    eventos selados produzem. Para cada registro:
    - os eventos começam por 'novo' e cada um parte da versão em que o anterior deixou o item;
    - registros.hash é a versão do último evento e registros.removido segue o último evento;
    - data, valor, orgao, pessoa e titulo são iguais aos do JSON da versão apontada;
    - a versão apontada existe e primeira_execucao é a do evento 'novo'.
    Assim, editar o valor exibido, apontar para outra versão ou desfazer uma remoção direto no banco
    quebra a verificação, mesmo que a cadeia de execuções continue intacta."""
    problemas, total = [], 0

    def falha(rid, texto):
        if len(problemas) < MAX_PROBLEMAS:
            problemas.append(f"registro {rid}: {texto}")

    estado = {}     # registro_id -> [ponteiro, removido, primeira_execucao, defeito]
    for rid, eid, tipo, antes, depois in con.execute(
            "SELECT registro_id, execucao_id, tipo, hash_antes, hash_depois FROM eventos ORDER BY registro_id, id"):
        st = estado.get(rid)
        if st is None:
            st = estado[rid] = [None, False, eid, None]
            if tipo != "novo" or antes is not None:
                st[3] = f"o primeiro evento é '{tipo}', não 'novo'"
            st[0] = depois
            continue
        if antes != st[0] and st[3] is None:
            st[3] = f"evento '{tipo}' da execução {eid} não parte da versão anterior"
        if tipo == "removido":
            st[1] = True
        elif tipo in ("alterado", "reaparecido"):
            st[0], st[1] = depois, False
        elif st[3] is None:
            st[3] = f"evento '{tipo}' repetido ou desconhecido na execução {eid}"
    for r in con.execute(
            "SELECT r.id, r.hash, r.removido, r.primeira_execucao, r.data, r.valor, r.orgao, r.pessoa, r.titulo, "
            "v.dados FROM registros r LEFT JOIN versoes v ON v.hash = r.hash ORDER BY r.id"):
        total += 1
        st = estado.pop(r["id"], None)
        if st is None:
            falha(r["id"], "não tem nenhum evento na cadeia")
            continue
        if st[3]:
            falha(r["id"], st[3])
        if r["hash"] != st[0]:
            falha(r["id"], "aponta para uma versão diferente da do último evento")
        if bool(r["removido"]) != st[1]:
            falha(r["id"], "a marca de removido não corresponde ao último evento")
        if r["primeira_execucao"] != st[2]:
            falha(r["id"], "primeira_execucao não é a do evento 'novo'")
        if r["dados"] is None:
            falha(r["id"], "a versão apontada não existe")
            continue
        d = json.loads(r["dados"])
        erradas = [c for c in COLUNAS_MATERIALIZADAS if not _mesmo_valor(c, r[c], d.get(c))]
        if erradas:
            falha(r["id"], "colunas diferentes da versão guardada: " + ", ".join(erradas))
    for rid in list(estado)[:20]:
        problemas.append(f"evento aponta para o registro {rid}, que não existe")
    return {"registros_conferidos": total, "problemas": problemas}


def verificar_cadeia(con, conferir_brutos=True, conferir_estado=True):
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
    saida = {"execucoes_conferidas": total, "ultimo_hash": anterior}
    if conferir_estado:
        est = verificar_estado(con)
        problemas += est["problemas"]
        saida["registros_conferidos"] = est["registros_conferidos"]
    saida["limite"] = ("A cadeia prova que o histórico guardado não foi editado depois de selado. Ela não prova, "
                       "sozinha, que nenhuma coleta recente foi apagada inteira: compare ultimo_hash com uma cópia "
                       "guardada fora do servidor (veja /api/auditoria/selo).")
    return {"ok": not problemas, **saida, "problemas": problemas}
