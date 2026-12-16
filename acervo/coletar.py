"""Rotina de coleta: baixa, limpa, compara com o que já existe e registra tudo na cadeia de auditoria.

Uso (de dentro da pasta transparencia/):
  python3 -m acervo.coletar                       # todas as fontes, período recente
  python3 -m acervo.coletar --fontes pncp_contratos,pncp_licitacoes
  python3 -m acervo.coletar --desde 2021          # carga histórica
  python3 -m acervo.coletar --verificar           # confere a cadeia de auditoria
"""
import argparse
import datetime as dt
import gzip
import json
import sys
import traceback

from . import banco
from .banco import canonico, sha256
from .fontes import FONTES, VIZINHOS, sem_acento

# Proteções contra a origem devolver dados incompletos (instabilidade, página faltando)
LIMITE_REMOCAO = 0.5   # não marca removidos se mais da metade do escopo sumiu de uma vez
MIN_PARA_LIMITE = 10


def agora():
    return dt.datetime.now().astimezone().isoformat(timespec="seconds")


def travar():
    """Impede duas coletas ao mesmo tempo (só no Linux; no Windows segue sem trava)."""
    try:
        import fcntl
    except ImportError:
        return None
    banco.PASTA_DADOS.mkdir(parents=True, exist_ok=True)
    f = open(banco.PASTA_DADOS / "coleta.lock", "w")
    try:
        fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        print("Outra coleta está rodando; saindo.")
        sys.exit(0)
    return f


def guardar_bruto(inicio, fonte_id, escopo, bruto):
    dia = inicio[:10].replace("-", "/")
    rel = f"brutos/{dia}/{inicio[11:19].replace(':', '')}-{fonte_id}-{escopo}.json.gz"
    arq = banco.PASTA_DADOS / rel
    arq.parent.mkdir(parents=True, exist_ok=True)
    arq.write_bytes(gzip.compress(bruto, mtime=0))
    return {"arquivo": rel, "escopo": escopo, "bytes": len(bruto), "sha256": sha256(arq.read_bytes())}


def aplicar(con, execucao_id, fonte_id, escopo, itens, quando, cont, avisos):
    existentes = {r["chave"]: r for r in con.execute(
        "SELECT id, chave, escopo, hash, removido FROM registros WHERE fonte = ?", (fonte_id,))}
    vistos = set()
    for chave, dados in itens:
        vistos.add(chave)
        texto = canonico(dados)
        h = sha256(texto)
        con.execute("INSERT OR IGNORE INTO versoes(hash, dados) VALUES (?, ?)", (h, texto))
        busca = sem_acento(" ".join(str(v) for v in dados.values() if v not in (None, "")))
        cols = (escopo, h, dados.get("data"), dados.get("valor"), dados.get("orgao"), dados.get("pessoa"),
                dados.get("titulo"), busca)
        r = existentes.get(chave)
        if r is None:
            cur = con.execute(
                "INSERT INTO registros(fonte, chave, escopo, hash, data, valor, orgao, pessoa, titulo, busca, "
                "primeira_execucao, ultima_execucao, alterado_em) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (fonte_id, chave, *cols, execucao_id, execucao_id, quando))
            evento = ("novo", None, h, cur.lastrowid)
        elif r["removido"] or r["hash"] != h:
            con.execute(
                "UPDATE registros SET escopo=?, hash=?, data=?, valor=?, orgao=?, pessoa=?, titulo=?, busca=?, "
                "ultima_execucao=?, alterado_em=?, removido=0 WHERE id=?", (*cols, execucao_id, quando, r["id"]))
            evento = ("reaparecido" if r["removido"] else "alterado", r["hash"], h, r["id"])
        else:
            con.execute("UPDATE registros SET ultima_execucao=?, escopo=? WHERE id=?", (execucao_id, escopo, r["id"]))
            continue
        con.execute("INSERT INTO eventos(execucao_id, registro_id, tipo, hash_antes, hash_depois) VALUES (?,?,?,?,?)",
                    (execucao_id, evento[3], evento[0], evento[1], evento[2]))
        cont[{"novo": "novos", "alterado": "alterados", "reaparecido": "reaparecidos"}[evento[0]]] += 1

    ativos = [r for r in existentes.values() if r["escopo"] == escopo and not r["removido"]]
    # Uma mudança no grupo regional não é uma remoção publicada pelo SUS.
    if fonte_id == "regiao" and escopo == "consultas":
        ativos = [r for r in ativos if r["chave"].split("-", 1)[0] in VIZINHOS]
    sumiram = [r for r in ativos if r["chave"] not in vistos]
    if not sumiram:
        return
    if not itens or (len(sumiram) >= MIN_PARA_LIMITE and len(sumiram) > LIMITE_REMOCAO * len(ativos)):
        avisos.append(f"{escopo}: {len(sumiram)} de {len(ativos)} itens não vieram da origem; "
                      f"remoção não aplicada por segurança (pode ser falha temporária)")
        return
    for r in sumiram:
        con.execute("UPDATE registros SET removido=1, alterado_em=? WHERE id=?", (quando, r["id"]))
        con.execute("INSERT INTO eventos(execucao_id, registro_id, tipo, hash_antes, hash_depois) "
                    "VALUES (?,?,'removido',?,NULL)", (execucao_id, r["id"], r["hash"]))
        cont["removidos"] += 1


def executar_fonte(con, fonte, escopos):
    inicio = agora()
    baixados, avisos, erros = [], [], []
    for escopo in escopos:          # baixa tudo antes de abrir a transação
        try:
            bruto = fonte.baixar(escopo)
            itens = fonte.limpar(escopo, bruto)
            baixados.append((escopo, bruto, itens))
            print(f"  {fonte.id} {escopo}: {len(itens)} itens")
        except Exception as e:
            erros.append(f"{escopo}: {e}")
            print(f"  {fonte.id} {escopo}: ERRO {e}", file=sys.stderr)
            traceback.print_exc()

    cont = dict(lidos=sum(len(i) for _, _, i in baixados), novos=0, alterados=0, removidos=0, reaparecidos=0)
    with con:   # uma transação por execução: ou entra tudo, ou nada
        anterior = con.execute("SELECT hash FROM execucoes ORDER BY id DESC LIMIT 1").fetchone()
        hash_anterior = anterior["hash"] if anterior else banco.HASH_ZERO
        cur = con.execute(
            "INSERT INTO execucoes(fonte, escopos, inicio, fim, status, hash_eventos, hash_anterior, hash) "
            "VALUES (?, ?, ?, '', 'rodando', '', ?, '')", (fonte.id, json.dumps(escopos), inicio, hash_anterior))
        eid = cur.lastrowid
        brutos = []
        for escopo, bruto, itens in baixados:
            brutos.append(guardar_bruto(inicio, fonte.id, escopo, bruto))
            aplicar(con, eid, fonte.id, escopo, itens, inicio, cont, avisos)
        status = "erro" if erros and not baixados else ("parcial" if erros else ("alerta" if avisos else "ok"))
        mensagem = "\n".join(erros + avisos) or None
        con.execute("UPDATE execucoes SET fim=?, status=?, lidos=?, novos=?, alterados=?, removidos=?, "
                    "reaparecidos=?, mensagem=?, brutos=? WHERE id=?",
                    (agora(), status, cont["lidos"], cont["novos"], cont["alterados"], cont["removidos"],
                     cont["reaparecidos"], mensagem, json.dumps(brutos, ensure_ascii=False), eid))
        con.execute("UPDATE execucoes SET hash_eventos=? WHERE id=?", (banco.hash_eventos(con, eid), eid))
        linha = con.execute("SELECT * FROM execucoes WHERE id=?", (eid,)).fetchone()
        con.execute("UPDATE execucoes SET hash=? WHERE id=?", (banco.selo(linha), eid))
    print(f"  -> execução {eid} [{status}] lidos={cont['lidos']} novos={cont['novos']} "
          f"alterados={cont['alterados']} removidos={cont['removidos']} reaparecidos={cont['reaparecidos']}")
    return status


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--fontes", help="ids separados por vírgula: " + ", ".join(FONTES))
    ap.add_argument("--desde", type=int, help="ano inicial para carga histórica")
    ap.add_argument("--escopos", help="escopos exatos, separados por vírgula (ex.: 2026-10 ou 2026)")
    ap.add_argument("--verificar", action="store_true", help="só confere a cadeia de auditoria")
    a = ap.parse_args()

    if a.verificar:
        r = banco.verificar_cadeia(banco.conectar())
        print(json.dumps(r, ensure_ascii=False, indent=2))
        sys.exit(0 if r["ok"] else 1)

    trava = travar()  # noqa: F841 (mantida aberta até o fim)
    con = banco.conectar()
    ids = a.fontes.split(",") if a.fontes else list(FONTES)
    hoje = dt.date.today()
    falhas = 0
    print(f"[{agora()}] coleta iniciada: {', '.join(ids)}")
    for fid in ids:
        fonte = FONTES[fid.strip()]
        escopos = a.escopos.split(",") if a.escopos else fonte.escopos_padrao(hoje, a.desde)
        if executar_fonte(con, fonte, escopos) == "erro":
            falhas += 1
    print(f"[{agora()}] coleta terminada")
    sys.exit(1 if falhas == len(ids) else 0)


if __name__ == "__main__":
    main()
