"""Site (acervo) e API JSON do acervo de transparência. Só biblioteca padrão do Python.

Uso: python3 -m acervo.servidor [--host 0.0.0.0] [--porta 8430]
"""
import argparse
import csv
import datetime as dt
import html
import io
import json
import re
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from . import banco
from .fontes import FONTES, sem_acento

TITULO = "Acervo de Transparência · Taquarituba/SP"
POR_PAGINA = 50
LIMITE_MAX = 500


# ---------------------------------------------------------------- consultas

def filtros_registros(p):
    """Monta o WHERE a partir dos parâmetros da URL. Devolve (sql, args)."""
    w, a = [], []
    if p.get("fonte"):
        w.append("r.fonte = ?"); a.append(p["fonte"])
    rem = p.get("removidos", "0")
    if rem in ("0", "1"):
        w.append("r.removido = ?"); a.append(int(rem))
    for termo in sem_acento(p.get("q", "")).split():
        w.append("r.busca LIKE ?"); a.append(f"%{termo}%")
    for campo in ("orgao", "pessoa"):
        if p.get(campo):
            w.append(f"r.{campo} LIKE ?"); a.append(f"%{p[campo]}%")
    if p.get("desde"):
        w.append("r.data >= ?"); a.append(p["desde"])
    if p.get("ate"):
        w.append("r.data <= ?"); a.append(p["ate"])
    if p.get("escopo"):
        w.append("r.escopo = ?"); a.append(p["escopo"])
    for nome, op in (("valor_min", ">="), ("valor_max", "<=")):
        if p.get(nome):
            try:
                a.append(float(p[nome].replace(",", "."))); w.append(f"r.valor {op} ?")
            except ValueError:
                pass
    return ("WHERE " + " AND ".join(w)) if w else "", a


ORDENS = {"data": "r.data ASC, r.id", "-data": "r.data DESC, r.id DESC", "valor": "r.valor ASC, r.id",
          "-valor": "r.valor DESC, r.id", "alterado": "r.alterado_em DESC, r.id DESC"}


def inteiro(v, padrao, minimo=1, maximo=None):
    try:
        n = max(minimo, int(v))
    except (TypeError, ValueError):
        n = padrao
    return min(n, maximo) if maximo else n


def buscar_registros(con, p, limite):
    where, args = filtros_registros(p)
    pagina = inteiro(p.get("pagina"), 1)
    ordem = ORDENS.get(p.get("ordem", "-data"), ORDENS["-data"])
    total, soma = con.execute(f"SELECT COUNT(*), SUM(r.valor) FROM registros r {where}", args).fetchone()
    linhas = con.execute(
        f"SELECT r.*, v.dados FROM registros r JOIN versoes v ON v.hash = r.hash {where} "
        f"ORDER BY {ordem} LIMIT ? OFFSET ?", [*args, limite, (pagina - 1) * limite]).fetchall()
    return total, soma, pagina, linhas


def registro_json(r, completo=True):
    d = {"id": r["id"], "fonte": r["fonte"], "chave": r["chave"], "escopo": r["escopo"],
         "removido_na_origem": bool(r["removido"]), "hash": r["hash"],
         "primeira_execucao": r["primeira_execucao"], "ultima_execucao": r["ultima_execucao"],
         "alterado_em": r["alterado_em"]}
    dados = json.loads(r["dados"])
    d["dados"] = dados if completo else {k: dados.get(k) for k in ("data", "valor", "orgao", "pessoa", "titulo", "link")}
    return d


def historico(con, rid):
    out = []
    for e in con.execute(
            "SELECT e.tipo, e.hash_antes, e.hash_depois, x.id AS execucao, x.inicio, v.dados FROM eventos e "
            "JOIN execucoes x ON x.id = e.execucao_id LEFT JOIN versoes v ON v.hash = e.hash_depois "
            "WHERE e.registro_id = ? ORDER BY e.id", (rid,)):
        out.append({"tipo": e["tipo"], "execucao": e["execucao"], "quando": e["inicio"],
                    "hash_antes": e["hash_antes"], "hash_depois": e["hash_depois"],
                    "dados": json.loads(e["dados"]) if e["dados"] else None})
    return out


def diferencas(antes, depois):
    chaves = sorted(set(antes) | set(depois))
    return [(k, antes.get(k), depois.get(k)) for k in chaves if antes.get(k) != depois.get(k)]


def info_fontes(con):
    est = {r["fonte"]: r for r in con.execute(
        "SELECT fonte, COUNT(*) n, SUM(removido) rem, MIN(data) ini, MAX(data) fim FROM registros GROUP BY fonte")}
    ult = {r["fonte"]: r for r in con.execute(
        "SELECT fonte, MAX(id) id, MAX(inicio) quando FROM execucoes WHERE status != 'erro' GROUP BY fonte")}
    out = []
    for f in FONTES.values():
        e, u = est.get(f.id), ult.get(f.id)
        out.append({"id": f.id, "nome": f.nome, "descricao": f.descricao, "publicador": f.publicador,
                    "periodicidade_origem": f.periodicidade,
                    "itens": (e["n"] - (e["rem"] or 0)) if e else 0, "removidos_na_origem": (e["rem"] or 0) if e else 0,
                    "data_mais_antiga": e["ini"] if e else None, "data_mais_recente": e["fim"] if e else None,
                    "ultima_coleta": u["quando"] if u else None, "ultima_execucao": u["id"] if u else None})
    return out


CAMPO_OK = re.compile(r"^[a-z_]{2,40}$")


def resumo(con, p):
    agrupar = p.get("agrupar", "pessoa")
    if agrupar in ("orgao", "pessoa", "escopo"):
        expr = f"r.{agrupar}"
    elif agrupar == "mes":
        expr = "substr(r.data, 1, 7)"
    elif agrupar == "ano":
        expr = "substr(r.data, 1, 4)"
    elif CAMPO_OK.match(agrupar):
        expr = f"json_extract(v.dados, '$.{agrupar}')"
    else:
        raise ValueError("agrupar inválido")
    where, args = filtros_registros(p)
    limite = inteiro(p.get("limite"), 50, 1, LIMITE_MAX)
    ordem = "grupo" if agrupar in ("mes", "ano") else "total DESC"
    linhas = con.execute(
        f"SELECT {expr} AS grupo, COUNT(*) AS itens, ROUND(SUM(r.valor), 2) AS total FROM registros r "
        f"JOIN versoes v ON v.hash = r.hash {where} GROUP BY grupo ORDER BY {ordem} LIMIT ?", [*args, limite])
    return {"agrupar": agrupar, "filtros": {k: v for k, v in p.items() if k not in ("agrupar", "limite")},
            "grupos": [dict(r) for r in linhas]}


# ---------------------------------------------------------------- formatação

def esc(s):
    return html.escape("" if s is None else str(s))


def reais(v):
    if v is None:
        return ""
    s = f"{abs(v):,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return ("−R$ " if v < 0 else "R$ ") + s


def data_br(s):
    if not s:
        return ""
    try:
        if len(s) > 10:
            return dt.datetime.fromisoformat(s).strftime("%d/%m/%Y %H:%M")
        return dt.date.fromisoformat(s).strftime("%d/%m/%Y")
    except ValueError:
        return s


def qs(p, **muda):
    q = {k: v for k, v in {**p, **muda}.items() if v not in (None, "")}
    return "?" + urllib.parse.urlencode(q) if q else ""


CSS = """
*{box-sizing:border-box}
body{margin:0;background:#fff;color:#111;font:18px/1.6 Georgia,"Times New Roman",serif}
main,header,footer{max-width:980px;margin:0 auto;padding:0 20px}
header{padding-top:28px;border-bottom:1px solid #ccc;padding-bottom:12px}
header a.marca{color:#111;text-decoration:none;font-size:1.35em;font-weight:bold}
nav{margin-top:6px;font-family:Arial,Helvetica,sans-serif;font-size:.85em}
nav a{margin-right:18px}
a{color:#0b3d91}
h1{font-size:1.6em;margin:28px 0 8px;font-weight:normal}
h2{font-size:1.2em;margin:32px 0 8px;border-bottom:1px solid #ddd;padding-bottom:4px;font-weight:normal}
p.sub,.meta{color:#444;font-size:.85em;font-family:Arial,Helvetica,sans-serif}
ol.lista{list-style:none;padding:0;margin:16px 0}
ol.lista li{padding:12px 0;border-bottom:1px solid #e5e5e5}
ol.lista .linha1{font-family:Arial,Helvetica,sans-serif;font-size:.8em;color:#444}
ol.lista .valor{float:right;font-family:Arial,Helvetica,sans-serif;font-weight:bold;color:#111;font-size:1.05em}
.removido{text-decoration:line-through;color:#666}
form.filtros{font-family:Arial,Helvetica,sans-serif;font-size:.85em;background:#f6f6f6;padding:12px;margin:16px 0;border:1px solid #e0e0e0}
form.filtros input,form.filtros select{font-size:1em;padding:4px 6px;margin:0 10px 6px 0;border:1px solid #999;background:#fff}
form.filtros input[name=q]{width:320px}
button{font-size:1em;padding:4px 14px;border:1px solid #111;background:#111;color:#fff;cursor:pointer}
dl{display:grid;grid-template-columns:220px 1fr;gap:6px 16px;margin:12px 0}
dt{color:#444;font-family:Arial,Helvetica,sans-serif;font-size:.85em;padding-top:3px}
dd{margin:0;word-break:break-word}
table{border-collapse:collapse;width:100%;font-family:Arial,Helvetica,sans-serif;font-size:.85em;margin:12px 0}
th,td{text-align:left;padding:6px 8px;border-bottom:1px solid #e5e5e5;vertical-align:top}
th{border-bottom:2px solid #111}
td.n{text-align:right;white-space:nowrap}
code{font-size:.85em;background:#f3f3f3;padding:1px 4px;word-break:break-all}
pre{background:#f6f6f6;padding:12px;overflow-x:auto;font-size:.8em}
.pag{font-family:Arial,Helvetica,sans-serif;margin:16px 0}
.pag a,.pag span{margin-right:14px}
.ok{color:#1a6b1a}.erro{color:#a40000}.alerta,.parcial{color:#8a5a00}
footer{margin-top:48px;padding:16px 20px 40px;border-top:1px solid #ccc;color:#444;font-family:Arial,Helvetica,sans-serif;font-size:.8em}
"""


def pagina(titulo, corpo):
    return f"""<!DOCTYPE html>
<html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(titulo)} · {esc(TITULO)}</title>
<link rel="alternate" type="application/json" href="/api">
<style>{CSS}</style></head><body>
<header><a class="marca" href="/">{esc(TITULO)}</a>
<nav><a href="/">Acervo</a><a href="/busca">Buscar</a><a href="/atualizacoes">Atualizações</a><a href="/sobre">Sobre e API</a></nav></header>
<main>{corpo}</main>
<footer>Dados públicos copiados automaticamente das fontes oficiais e limpos por script, sem edição manual.
Sempre confira na origem antes de citar. Cada atualização fica registrada em
<a href="/atualizacoes">Atualizações</a>, com hash encadeado para auditoria.</footer>
</body></html>"""


def form_filtros(p, fonte=None):
    sel = '<select name="fonte"><option value="">todas as fontes</option>' + "".join(
        f'<option value="{f.id}"{" selected" if p.get("fonte") == f.id else ""}>{esc(f.nome)}</option>'
        for f in FONTES.values()) + "</select>" if not fonte else f'<input type="hidden" name="fonte" value="{esc(fonte)}">'
    ordem = "".join(f'<option value="{k}"{" selected" if p.get("ordem", "-data") == k else ""}>{n}</option>'
                    for k, n in (("-data", "mais recentes"), ("data", "mais antigos"),
                                 ("-valor", "maior valor"), ("valor", "menor valor"),
                                 ("alterado", "alterados por último")))
    return f"""<form class="filtros" method="get">
<input name="q" value="{esc(p.get('q'))}" placeholder="buscar (ex.: merenda, nome do fornecedor, CNPJ)">{sel}<br>
de <input type="date" name="desde" value="{esc(p.get('desde'))}"> até <input type="date" name="ate" value="{esc(p.get('ate'))}">
valor mín. <input name="valor_min" size="8" value="{esc(p.get('valor_min'))}">
<select name="ordem">{ordem}</select>
<label><input type="checkbox" name="removidos" value="todos"{" checked" if p.get("removidos") == "todos" else ""}> incluir removidos</label>
<button>Filtrar</button></form>"""


def lista_html(con, p, fonte=None):
    total, soma, pag, linhas = buscar_registros(con, p, POR_PAGINA)
    itens = []
    for r in linhas:
        cls = ' class="removido"' if r["removido"] else ""
        nome_fonte = "" if fonte else f" · {esc(FONTES[r['fonte']].nome) if r['fonte'] in FONTES else esc(r['fonte'])}"
        itens.append(
            f'<li><span class="valor">{reais(r["valor"])}</span>'
            f'<div class="linha1">{data_br(r["data"])} · {esc(r["orgao"])}{nome_fonte}'
            f'{" · removido na origem" if r["removido"] else ""}</div>'
            f'<a href="/registro/{r["id"]}"{cls}>{esc(r["titulo"])}</a></li>')
    paginas = max(1, -(-total // POR_PAGINA))
    nav = '<div class="pag">'
    if pag > 1:
        nav += f'<a href="{qs(p, pagina=pag - 1)}">← anterior</a>'
    nav += f"<span>página {pag} de {paginas}</span>"
    if pag < paginas:
        nav += f'<a href="{qs(p, pagina=pag + 1)}">próxima →</a>'
    api = "/api/registros" + qs(p, limite=POR_PAGINA)
    csvq = "/api/registros" + qs({**p, "formato": "csv", "limite": LIMITE_MAX})
    nav += f'· <a href="{esc(api)}">ver em JSON</a> · <a href="{esc(csvq)}">baixar CSV</a></div>'
    resumo_txt = f"<p class='sub'>{total:,} itens".replace(",", ".") + (f" · soma dos valores: {reais(soma)}" if soma else "") + "</p>"
    return resumo_txt + (f'<ol class="lista">{"".join(itens)}</ol>' if itens else "<p>Nada encontrado.</p>") + nav


def html_inicio(con, p):
    fontes = info_fontes(con)
    corpo = ["<h1>Acervo de dados públicos de Taquarituba/SP</h1>",
             "<p>Despesas, receitas, contratos e licitações da Prefeitura e da Câmara, copiados automaticamente "
             "dos portais oficiais, organizados e guardados com histórico de cada mudança.</p>",
             '<form class="filtros" action="/busca"><input name="q" placeholder="buscar em todo o acervo"> <button>Buscar</button></form>',
             "<h2>Coleções</h2><ol class='lista'>"]
    for f in fontes:
        per = f"de {data_br(f['data_mais_antiga'])} a {data_br(f['data_mais_recente'])}" if f["data_mais_antiga"] else "ainda sem dados"
        corpo.append(
            f"<li><span class='valor'>{f['itens']:,} itens</span>".replace(",", ".") +
            f"<div class='linha1'>{esc(f['publicador'])} · {per}</div>"
            f"<a href='/fonte/{f['id']}'>{esc(f['nome'])}</a><div class='meta'>{esc(f['descricao'])} "
            f"Última coleta: {data_br(f['ultima_coleta']) or 'nunca'}.</div></li>")
    corpo.append("</ol>")
    ult = con.execute("SELECT * FROM execucoes ORDER BY id DESC LIMIT 5").fetchall()
    if ult:
        corpo.append("<h2>Últimas atualizações</h2>" + tabela_execucoes(ult) + "<p><a href='/atualizacoes'>ver todas</a></p>")
    return pagina("Início", "".join(corpo))


def html_fonte(con, fid, p):
    f = FONTES.get(fid)
    if not f:
        return None
    p = {**p, "fonte": fid}
    return pagina(f.nome, f"<h1>{esc(f.nome)}</h1><p class='sub'>{esc(f.publicador)} · atualização na origem: "
                          f"{esc(f.periodicidade)}</p><p>{esc(f.descricao)}</p>"
                  + form_filtros(p, fid) + lista_html(con, p, fid))


def html_busca(con, p):
    return pagina("Buscar", "<h1>Buscar no acervo</h1>" + form_filtros(p) + lista_html(con, p))


def html_registro(con, rid):
    r = con.execute("SELECT r.*, v.dados FROM registros r JOIN versoes v ON v.hash=r.hash WHERE r.id=?", (rid,)).fetchone()
    if not r:
        return None
    d = json.loads(r["dados"])
    f = FONTES.get(r["fonte"])
    linhas = []
    primeiro = ["data", "valor", "orgao", "pessoa", "evento", "objeto", "modalidade", "situacao"]
    nomes = {"orgao": "órgão", "pessoa": "fornecedor / contratado", "situacao": "situação"}
    for k in primeiro + sorted(k for k in d if k not in primeiro):
        v = d.get(k)
        if v in (None, "") or k == "titulo":
            continue
        rot = esc(nomes.get(k, k.replace("_", " ")))
        if (k == "valor" or k.startswith("valor_")) and isinstance(v, (int, float)):
            v = reais(v)
        elif k == "data" or k.startswith(("vigencia_", "publicado_", "atualizado_", "abertura_", "encerramento_")):
            v = data_br(v)
        if k in ("link", "sistema_origem"):
            linhas.append(f'<dt>{rot}</dt><dd><a href="{esc(v)}" rel="noopener noreferrer">{esc(v)}</a></dd>')
        else:
            linhas.append(f"<dt>{rot}</dt><dd>{esc(v)}</dd>")
    hist = historico(con, rid)
    hl, anterior = [], {}
    for h in hist:
        det = ""
        if h["tipo"] == "alterado" and h["dados"]:
            det = "<br>" + "<br>".join(f"<code>{esc(k)}</code>: {esc(a)} → {esc(b)}" for k, a, b in diferencas(anterior, h["dados"]))
        hl.append(f"<tr><td>{data_br(h['quando'])}</td><td><a href='/atualizacoes/{h['execucao']}'>#{h['execucao']}</a></td>"
                  f"<td>{h['tipo']}{det}</td><td><code>{esc((h['hash_depois'] or '')[:16])}</code></td></tr>")
        if h["dados"]:
            anterior = h["dados"]
    aviso = "<p class='erro'>Este item não aparece mais na fonte de origem. Mantido aqui como registro histórico.</p>" if r["removido"] else ""
    corpo = (f"<p class='sub'><a href='/fonte/{r['fonte']}'>{esc(f.nome if f else r['fonte'])}</a></p>"
             f"<h1>{esc(d.get('titulo'))}</h1>{aviso}<dl>{''.join(linhas)}</dl>"
             f"<h2>Histórico deste item</h2><table><tr><th>quando</th><th>coleta</th><th>o que houve</th><th>hash da versão</th></tr>"
             f"{''.join(hl)}</table>"
             f"<p class='meta'>Chave na origem: <code>{esc(r['chave'])}</code> · "
             f"<a href='/api/registros/{rid}'>ver em JSON</a></p>")
    return pagina(d.get("titulo") or "Registro", corpo)


def tabela_execucoes(linhas):
    t = ["<table><tr><th>#</th><th>quando</th><th>fonte</th><th>situação</th><th class='n'>lidos</th>"
         "<th class='n'>novos</th><th class='n'>alterados</th><th class='n'>removidos</th></tr>"]
    for e in linhas:
        nome = FONTES[e["fonte"]].nome if e["fonte"] in FONTES else e["fonte"]
        t.append(f"<tr><td><a href='/atualizacoes/{e['id']}'>{e['id']}</a></td><td>{data_br(e['inicio'])}</td>"
                 f"<td>{esc(nome)}</td><td class='{esc(e['status'])}'>{esc(e['status'])}</td><td class='n'>{e['lidos']}</td>"
                 f"<td class='n'>{e['novos']}</td><td class='n'>{e['alterados'] + e['reaparecidos']}</td>"
                 f"<td class='n'>{e['removidos']}</td></tr>")
    return "".join(t) + "</table>"


def html_atualizacoes(con, p):
    pag = inteiro(p.get("pagina"), 1)
    linhas = con.execute("SELECT * FROM execucoes ORDER BY id DESC LIMIT ? OFFSET ?", (POR_PAGINA, (pag - 1) * POR_PAGINA)).fetchall()
    total = con.execute("SELECT COUNT(*) FROM execucoes").fetchone()[0]
    nav = '<div class="pag">' + (f'<a href="?pagina={pag - 1}">← mais novas</a>' if pag > 1 else "") + \
          (f'<a href="?pagina={pag + 1}">mais antigas →</a>' if pag * POR_PAGINA < total else "") + "</div>"
    corpo = ("<h1>Registro de atualizações</h1><p>Cada coleta vira uma linha aqui, com o que entrou, mudou ou sumiu da origem. "
             "As linhas são encadeadas: o selo (hash SHA-256) de cada coleta inclui o selo da anterior, então qualquer "
             "edição posterior no histórico quebra a cadeia. <a href='/api/auditoria/verificar'>Conferir a cadeia agora</a>.</p>"
             + tabela_execucoes(linhas) + nav)
    return pagina("Atualizações", corpo)


def html_execucao(con, eid, p):
    e = con.execute("SELECT * FROM execucoes WHERE id=?", (eid,)).fetchone()
    if not e:
        return None
    pag = inteiro(p.get("pagina"), 1)
    tipo = p.get("tipo")
    w, a = "WHERE e.execucao_id=?", [eid]
    if tipo:
        w += " AND e.tipo=?"; a.append(tipo)
    evs = con.execute(f"SELECT e.tipo, r.id, r.titulo, r.valor, r.data FROM eventos e JOIN registros r ON r.id=e.registro_id "
                      f"{w} ORDER BY e.id LIMIT ? OFFSET ?", [*a, POR_PAGINA, (pag - 1) * POR_PAGINA]).fetchall()
    n = con.execute(f"SELECT COUNT(*) FROM eventos e {w}", a).fetchone()[0]
    brutos = json.loads(e["brutos"])
    dl = "".join(f"<dt>{k}</dt><dd>{esc(v)}</dd>" for k, v in (
        ("fonte", FONTES[e["fonte"]].nome if e["fonte"] in FONTES else e["fonte"]), ("início", data_br(e["inicio"])),
        ("fim", data_br(e["fim"])), ("situação", e["status"]), ("períodos consultados", ", ".join(json.loads(e["escopos"]))),
        ("lidos", e["lidos"]), ("novos", e["novos"]), ("alterados", e["alterados"]), ("reaparecidos", e["reaparecidos"]),
        ("removidos", e["removidos"]), ("mensagem", e["mensagem"] or "—")))
    selos = (f"<dt>hash dos eventos</dt><dd><code>{e['hash_eventos']}</code></dd>"
             f"<dt>selo da anterior</dt><dd><code>{e['hash_anterior']}</code></dd>"
             f"<dt>selo desta coleta</dt><dd><code>{e['hash']}</code></dd>")
    tb = "".join(f"<tr><td>{esc(b['escopo'])}</td><td class='n'>{b['bytes']:,}</td><td><code>{esc(b['sha256'])}</code></td></tr>".replace(",", ".")
                 for b in brutos)
    filtros = " · ".join(f"<a href='?tipo={t}'>{t}</a>" for t in ("novo", "alterado", "removido", "reaparecido"))
    lis = "".join(f"<li><span class='valor'>{reais(v['valor'])}</span><div class='linha1'>{esc(v['tipo'])} · {data_br(v['data'])}</div>"
                  f"<a href='/registro/{v['id']}'>{esc(v['titulo'])}</a></li>" for v in evs)
    nav = '<div class="pag">' + (f'<a href="{qs(p, pagina=pag - 1)}">← anterior</a>' if pag > 1 else "") + \
          f"<span>{n} eventos</span>" + (f'<a href="{qs(p, pagina=pag + 1)}">próxima →</a>' if pag * POR_PAGINA < n else "") + "</div>"
    corpo = (f"<h1>Coleta #{eid}</h1><dl>{dl}{selos}</dl>"
             f"<h2>Arquivos brutos guardados</h2><p class='meta'>Resposta original da fonte, guardada sem alteração "
             f"no servidor (pasta dados/), com o SHA-256 abaixo.</p><table><tr><th>período</th><th class='n'>bytes</th><th>sha256</th></tr>{tb}</table>"
             f"<h2>O que mudou</h2><p class='meta'>Filtrar: {filtros} · <a href='/atualizacoes/{eid}'>todos</a></p>"
             f"<ol class='lista'>{lis}</ol>{nav}<p class='meta'><a href='/api/execucoes/{eid}'>ver em JSON</a></p>")
    return pagina(f"Coleta #{eid}", corpo)


def html_sobre(base):
    ex = [("/api/fontes", "lista das coleções, quantos itens e quando foram atualizadas"),
          ("/api/registros?fonte=pncp_contratos&q=merenda", "busca por palavras (sem acento, todas precisam aparecer)"),
          ("/api/registros?fonte=tce_despesas&pessoa=NOME&desde=2026-01-01&ordem=-valor", "filtros por fornecedor, período e ordem"),
          ("/api/registros/1", "um item completo, com todas as versões que já teve"),
          ("/api/resumo?fonte=tce_despesas&agrupar=pessoa&desde=2026-01-01", "soma por fornecedor (também: orgao, mes, ano, evento, modalidade...)"),
          ("/api/execucoes", "registro de coletas"),
          ("/api/auditoria/verificar", "recalcula e confere toda a cadeia de hashes"),
          ("/llms.txt", "instruções resumidas para agentes de IA")]
    lis = "".join(f"<li><a href='{esc(u)}'><code>{esc(u)}</code></a><div class='meta'>{esc(d)}</div></li>" for u, d in ex)
    corpo = f"""<h1>Sobre o acervo e a API</h1>
<p>Um script no servidor consulta as fontes oficiais várias vezes ao dia, limpa os dados (datas, valores, nomes,
documentos) e compara com o que já estava guardado. Nada é apagado: se um item muda ou some da origem, a versão antiga
continua aqui, e a mudança entra no <a href="/atualizacoes">registro de atualizações</a>.</p>
<h2>Fontes</h2><ul>{"".join(f"<li><b>{esc(f.nome)}</b>: {esc(f.publicador)}. {esc(f.descricao)}</li>" for f in FONTES.values())}</ul>
<h2>Privacidade</h2><p>Pessoas físicas aparecem só com o código do TCE ou com o CPF mascarado (***.123.456-**), como no
Portal da Transparência federal.</p>
<h2>API para programas e agentes de IA</h2>
<p>Tudo é JSON, sem chave de acesso, só leitura. Endereço base: <code>{esc(base)}</code>.
Parâmetros de <code>/api/registros</code>: <code>fonte, q, orgao, pessoa, desde, ate</code> (AAAA-MM-DD),
<code>valor_min, valor_max, escopo, removidos</code> (0 padrão, 1 ou todos), <code>ordem</code> (data, -data, valor, -valor, alterado),
<code>limite</code> (até {LIMITE_MAX}), <code>pagina</code>, <code>formato=csv</code>.</p><ol class="lista">{lis}</ol>
<h2>Como conferir a auditoria</h2>
<p>Cada versão de um item é guardada pelo SHA-256 do seu JSON canônico (chaves ordenadas, UTF-8, sem espaços).
Cada coleta tem um selo SHA-256 que cobre seus números, a lista de eventos, os hashes dos arquivos brutos e o selo da
coleta anterior. Mudar qualquer coisa no passado quebra a cadeia, e <a href="/api/auditoria/verificar">/api/auditoria/verificar</a> aponta onde.</p>"""
    return pagina("Sobre e API", corpo)


def llms_txt(base):
    fontes = "\n".join(f"- {f.id}: {f.nome}. {f.descricao} Origem: {f.publicador}." for f in FONTES.values())
    return f"""# Acervo de Transparência de Taquarituba/SP

> API JSON somente leitura, sem autenticação, com dados públicos de despesas, receitas, contratos e licitações
> do município de Taquarituba/SP (IBGE 3553807), coletados de fontes oficiais por script e com histórico auditável.

Base: {base}

## Fontes (parâmetro fonte)
{fontes}

## Endpoints
- GET /api : índice da API e parâmetros
- GET /api/fontes : coleções, total de itens, período coberto e data da última coleta
- GET /api/registros : lista paginada. Parâmetros: fonte, q (palavras, sem acento), orgao, pessoa, desde, ate (AAAA-MM-DD), valor_min, valor_max, escopo, removidos (0|1|todos), ordem (data|-data|valor|-valor|alterado), limite (máx {LIMITE_MAX}), pagina, formato=csv
- GET /api/registros/{{id}} : item completo e histórico de versões
- GET /api/resumo : totais agrupados. agrupar = orgao | pessoa | mes | ano | escopo | qualquer campo dos dados (ex.: evento, modalidade, situacao). Aceita os mesmos filtros de /api/registros
- GET /api/execucoes e /api/execucoes/{{id}} : registro de coletas e eventos
- GET /api/auditoria/verificar : confere a cadeia de hashes

## Como usar bem
- Campos comuns em todo item: data, valor (reais, float), orgao, pessoa (fornecedor), titulo, link (página na origem).
- Em tce_despesas, o mesmo empenho aparece em vários eventos (Empenhado, Valor Liquidado, Valor Pago, Anulação, Reforço). Para saber quanto foi pago, filtre q="valor pago" ou agrupe por evento; não some todos os eventos juntos.
- Em tce_receitas, valores negativos são deduções (por exemplo, a parte do ICMS e do FPM que vai para o FUNDEB).
- Itens com removido_na_origem=true sumiram da fonte; são mantidos como histórico.
- Antes de publicar um número, confira no link de origem do item e cite a fonte e a data da coleta.
"""


def api_indice(base):
    return {"nome": TITULO, "base": base, "autenticacao": "nenhuma (somente leitura)",
            "documentacao": base + "/sobre", "para_agentes": base + "/llms.txt",
            "endpoints": {
                "/api/fontes": "coleções disponíveis e situação",
                "/api/registros": "lista filtrável. Parâmetros: fonte, q, orgao, pessoa, desde, ate, valor_min, valor_max, "
                                  "escopo, removidos (0|1|todos), ordem (data|-data|valor|-valor|alterado), limite, pagina, formato=csv",
                "/api/registros/{id}": "item completo com histórico",
                "/api/resumo": "totais agrupados: agrupar=orgao|pessoa|mes|ano|escopo|<campo dos dados>, com os mesmos filtros",
                "/api/execucoes": "registro de coletas (parâmetros: fonte, limite, pagina)",
                "/api/execucoes/{id}": "uma coleta e seus eventos (parâmetros: tipo, limite, pagina)",
                "/api/auditoria/verificar": "recalcula a cadeia de hashes"},
            "fontes": list(FONTES)}


# ---------------------------------------------------------------- HTTP

class Manipulador(BaseHTTPRequestHandler):
    server_version = "AcervoTransparencia/1.0"

    def log_message(self, fmt, *args):
        print(f"{self.address_string()} {fmt % args}", flush=True)

    def base(self):
        # Atrás do Cloudflare Tunnel o pedido chega em http, mas o visitante usou https.
        proto = self.headers.get("X-Forwarded-Proto", "http").split(",")[0].strip()
        if proto not in ("http", "https"):
            proto = "http"
        return f"{proto}://{self.headers.get('Host', 'localhost')}"

    def enviar(self, status, corpo, tipo="text/html; charset=utf-8", extra=None):
        dados = corpo.encode("utf-8") if isinstance(corpo, str) else corpo
        self.send_response(status)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(dados)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Cache-Control", "no-cache")
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(dados)

    def json(self, obj, status=200):
        self.enviar(status, json.dumps(obj, ensure_ascii=False, indent=1), "application/json; charset=utf-8")

    def do_HEAD(self):
        self.do_GET()

    def do_GET(self):
        url = urllib.parse.urlsplit(self.path)
        caminho = url.path.rstrip("/") or "/"
        p = {k: v[-1] for k, v in urllib.parse.parse_qs(url.query).items()}
        con = banco.conectar(somente_leitura=True)
        try:
            self.rotear(con, caminho, p)
        except ValueError as e:
            self.json({"erro": str(e)}, 400) if caminho.startswith("/api") else self.enviar(400, pagina("Erro", f"<h1>Pedido inválido</h1><p>{esc(e)}</p>"))
        except Exception as e:  # noqa: BLE001
            print("ERRO", caminho, repr(e), flush=True)
            self.json({"erro": "erro interno"}, 500) if caminho.startswith("/api") else self.enviar(500, pagina("Erro", "<h1>Erro interno</h1>"))
        finally:
            con.close()

    def rotear(self, con, c, p):
        m = re.fullmatch
        if c == "/":
            return self.enviar(200, html_inicio(con, p))
        if c == "/busca":
            return self.enviar(200, html_busca(con, p))
        if c == "/sobre":
            return self.enviar(200, html_sobre(self.base()))
        if c == "/atualizacoes":
            return self.enviar(200, html_atualizacoes(con, p))
        if c == "/llms.txt":
            return self.enviar(200, llms_txt(self.base()), "text/plain; charset=utf-8")
        if c == "/robots.txt":
            return self.enviar(200, "User-agent: *\nAllow: /\n", "text/plain; charset=utf-8")
        if x := m(r"/fonte/([a-z_]+)", c):
            return self.html_ou_404(html_fonte(con, x[1], p))
        if x := m(r"/registro/(\d+)", c):
            return self.html_ou_404(html_registro(con, int(x[1])))
        if x := m(r"/atualizacoes/(\d+)", c):
            return self.html_ou_404(html_execucao(con, int(x[1]), p))
        # ---------- API
        if c == "/api":
            return self.json(api_indice(self.base()))
        if c == "/api/fontes":
            return self.json({"fontes": info_fontes(con)})
        if c == "/api/registros":
            limite = inteiro(p.get("limite"), POR_PAGINA, 1, LIMITE_MAX)
            total, soma, pag, linhas = buscar_registros(con, p, limite)
            if p.get("formato") == "csv":
                return self.csv(linhas)
            return self.json({"total": total, "soma_valor": round(soma, 2) if soma is not None else None,
                              "pagina": pag, "limite": limite, "paginas": max(1, -(-total // limite)),
                              "registros": [registro_json(r, p.get("completo", "1") != "0") for r in linhas]})
        if x := m(r"/api/registros/(\d+)", c):
            r = con.execute("SELECT r.*, v.dados FROM registros r JOIN versoes v ON v.hash=r.hash WHERE r.id=?", (int(x[1]),)).fetchone()
            if not r:
                return self.json({"erro": "não encontrado"}, 404)
            return self.json({**registro_json(r), "historico": historico(con, r["id"])})
        if c == "/api/resumo":
            return self.json(resumo(con, p))
        if c == "/api/execucoes":
            limite = inteiro(p.get("limite"), POR_PAGINA, 1, LIMITE_MAX)
            pag = inteiro(p.get("pagina"), 1)
            w, a = ("WHERE fonte=?", [p["fonte"]]) if p.get("fonte") else ("", [])
            linhas = con.execute(f"SELECT * FROM execucoes {w} ORDER BY id DESC LIMIT ? OFFSET ?", [*a, limite, (pag - 1) * limite])
            return self.json({"execucoes": [{**dict(e), "escopos": json.loads(e["escopos"]), "brutos": json.loads(e["brutos"])} for e in linhas]})
        if x := m(r"/api/execucoes/(\d+)", c):
            e = con.execute("SELECT * FROM execucoes WHERE id=?", (int(x[1]),)).fetchone()
            if not e:
                return self.json({"erro": "não encontrado"}, 404)
            limite = inteiro(p.get("limite"), 200, 1, 2000)
            pag = inteiro(p.get("pagina"), 1)
            w, a = "WHERE e.execucao_id=?", [e["id"]]
            if p.get("tipo"):
                w += " AND e.tipo=?"; a.append(p["tipo"])
            evs = con.execute(f"SELECT e.tipo, e.hash_antes, e.hash_depois, r.id AS registro_id, r.fonte, r.chave, r.titulo "
                              f"FROM eventos e JOIN registros r ON r.id=e.registro_id {w} ORDER BY e.id LIMIT ? OFFSET ?",
                              [*a, limite, (pag - 1) * limite])
            return self.json({**dict(e), "escopos": json.loads(e["escopos"]), "brutos": json.loads(e["brutos"]),
                              "eventos": [dict(v) for v in evs], "pagina": pag, "limite": limite})
        if c == "/api/auditoria/verificar":
            return self.json(banco.verificar_cadeia(con))
        if c.startswith("/api"):
            return self.json({"erro": "endereço não existe", "veja": "/api"}, 404)
        self.enviar(404, pagina("Não encontrado", "<h1>Página não encontrada</h1><p><a href='/'>Voltar ao acervo</a></p>"))

    def html_ou_404(self, corpo):
        if corpo is None:
            return self.enviar(404, pagina("Não encontrado", "<h1>Não encontrado</h1><p><a href='/'>Voltar ao acervo</a></p>"))
        self.enviar(200, corpo)

    def csv(self, linhas):
        buf = io.StringIO()
        dados = [json.loads(r["dados"]) for r in linhas]
        campos = ["id", "fonte", "removido_na_origem"] + sorted({k for d in dados for k in d})
        w = csv.DictWriter(buf, fieldnames=campos, extrasaction="ignore")
        w.writeheader()
        for r, d in zip(linhas, dados):
            w.writerow({"id": r["id"], "fonte": r["fonte"], "removido_na_origem": r["removido"], **d})
        self.enviar(200, "﻿" + buf.getvalue(), "text/csv; charset=utf-8",
                    {"Content-Disposition": 'attachment; filename="acervo.csv"'})


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", default="0.0.0.0")
    ap.add_argument("--porta", type=int, default=8430)
    a = ap.parse_args()
    banco.conectar().close()   # cria o banco se ainda não existir
    srv = ThreadingHTTPServer((a.host, a.porta), Manipulador)
    srv.daemon_threads = True
    print(f"Acervo no ar em http://{a.host}:{a.porta}", flush=True)
    srv.serve_forever()


if __name__ == "__main__":
    main()
