"""Cruzamentos anuais. As contas da DCA são hierárquicas e não aditivas."""
import json
import re

from .painel import painel


GRUPOS = {
    "saude": ("Saúde", "pago"),
    "educacao": ("Educação", "pago"),
    "saneamento": ("Saneamento", "pago"),
    "pessoal": ("Funcionalismo · pessoal e encargos sociais", "pago"),
    "uniao_corrente": ("Transferências correntes da União e suas entidades", "receita_bruta"),
}
DETALHES = {
    "pessoal": ("vencimentos", "variaveis"),
    "uniao_corrente": ("fpm", "sus", "fnde"),
}


def percentual(valor, base):
    if valor is not None and base is not None and base > 0:
        return round(100 * valor / base, 2)


def series(con, fonte):
    anos = {}
    for rid, texto in con.execute("""
        SELECT r.id, v.dados FROM registros r JOIN versoes v USING(hash)
        WHERE r.fonte=? AND r.removido=0 ORDER BY r.chave""", (fonte,)):
        d = json.loads(texto)
        if "indicador" not in d or "conta" not in d:
            continue
        anos.setdefault(str(d["ano"]), {})[d["indicador"]] = {
            "registro": rid, "nome": d["conta"], "medida": d["medida"],
            **{k: d[k] for k in ("prestador", "unidade") if k in d}}
    return anos


def esgotamento(con):
    dados = series(con, "ibge_esgoto")
    if not dados:
        return None
    ano = max(dados)
    categorias = dados[ano]
    base = categorias.get("46292", {}).get("medida")
    for item in categorias.values():
        item["percentual"] = percentual(item["medida"], base)
    return {"ano": ano, "categorias": categorias,
            "universo": "Moradores em domicílios particulares permanentes ocupados",
            "nota": "46292 é o total. 46290 inclui 72110 e 72111. Ligação à rede não comprova tratamento."}


def temas(con, ano=None, *, painel_pronto=None):
    if ano is not None and not re.fullmatch("[1-9][0-9]{3}", ano):
        raise ValueError("Informe um ano com quatro algarismos")
    anos = series(con, "tesouro_dca")
    ano = ano or max(anos, default=None)
    atual = anos.get(ano, {})
    anterior = anos.get(str(int(ano) - 1), {}) if ano else {}
    cidade = (painel_pronto or painel(con, ano)) if atual else None
    pop = cidade["populacao"] if cidade else None

    ipca_series = series(con, "ibge_ipca")
    ipca_ano = ipca_series.get(ano, {}).get("ipca_media_anual", {}).get("medida") if ano else None
    ipca_ant = ipca_series.get(str(int(ano) - 1), {}).get("ipca_media_anual", {}).get("medida") if ano else None
    inflacao_pct = percentual(ipca_ano - ipca_ant, ipca_ant) if ipca_ano and ipca_ant else None

    grupos = {}
    for chave, (nome, base) in GRUPOS.items():
        valor = atual.get(chave, {}).get("medida")
        antes = anterior.get(chave, {}).get("medida")
        total = atual.get(base, {}).get("medida")
        partes = DETALHES.get(chave, [k for k in atual if k.startswith(chave + "_")])
        var_nom = percentual(valor - antes, antes) if valor is not None and antes else None
        var_real = None
        if valor is not None and antes and ipca_ano and ipca_ant:
            antes_corr = antes * (ipca_ano / ipca_ant)
            var_real = percentual(valor - antes_corr, antes_corr)
        grupos[chave] = {
            "titulo": nome, "valor": valor, "base": base,
            "percentual": percentual(valor, total),
            "por_habitante": round(valor / pop, 2) if pop and valor is not None else None,
            "anterior": antes,
            "variacao_pct": var_nom,
            "variacao_real_pct": var_real,
            "detalhes": [k for k in partes if k in atual],
        }

    # Autonomia tributária, investimentos e todas as funções pagas da DCA
    rec_cor = atual.get("receita_corrente", {}).get("medida")
    trib = atual.get("tributos_proprios", {}).get("medida")
    transf_cor = atual.get("transferencias_correntes", {}).get("medida")
    pago_tot = atual.get("pago", {}).get("medida")
    inv = atual.get("investimentos", {}).get("medida")
    terc = atual.get("terceiro_setor", {}).get("medida")
    autonomia = {
        "receita_corrente": rec_cor,
        "tributos_proprios": trib,
        "tributos_pct_corrente": percentual(trib, rec_cor),
        "transferencias_correntes": transf_cor,
        "transferencias_pct_corrente": percentual(transf_cor, rec_cor),
        "iptu": atual.get("iptu", {}).get("medida"),
        "iss": atual.get("iss", {}).get("medida"),
        "itbi": atual.get("itbi", {}).get("medida"),
        "icms": atual.get("icms", {}).get("medida"),
        "ipva": atual.get("ipva", {}).get("medida"),
        "operacoes_credito": atual.get("operacoes_credito", {}).get("medida"),
        "investimentos": inv,
        "investimentos_pct_pago": percentual(inv, pago_tot),
        "investimentos_por_habitante": round(inv / pop, 2) if pop and inv is not None else None,
        "terceiro_setor": terc,
        "terceiro_setor_pct_pago": percentual(terc, pago_tot),
    } if atual else None

    chaves_funcoes = ("legislativa", "administracao", "seguranca", "assistencia_social",
                      "previdencia", "saude", "educacao", "cultura", "urbanismo", "saneamento",
                      "gestao_ambiental", "agricultura", "transporte", "desporto_lazer", "encargos_especiais")
    funcoes_pagas = sorted(
        [{"indicador": k, "nome": atual[k]["nome"], "valor": atual[k]["medida"],
          "percentual": percentual(atual[k]["medida"], pago_tot), "registro": atual[k]["registro"]}
         for k in chaves_funcoes if k in atual],
        key=lambda x: -(x["valor"] or 0),
    )

    # Limites fiscais e orçamento (RGF / RREO)
    fiscal_all = series(con, "tesouro_fiscal")
    fiscal = fiscal_all.get(ano, {}) if ano else {}

    # Emendas federais CGU no ano
    emendas_ano = None
    if ano:
        em_rows = con.execute("""
            SELECT r.id, r.valor, r.orgao, r.pessoa, v.dados
            FROM registros r JOIN versoes v USING(hash)
            WHERE r.fonte = 'cgu_emendas' AND r.removido = 0 AND r.data BETWEEN ? AND ?
            ORDER BY r.valor DESC
        """, (f"{ano}-01-01", f"{ano}-12-31")).fetchall()
        if em_rows:
            # Lançamento sem valor na origem é desconhecido, não R$ 0: com algum faltando o total vira null
            # (total_conhecido traz a soma dos que têm valor, identificada como parcial).
            sem_valor = sum(1 for r in em_rows if r["valor"] is None)
            conhecido = round(sum(r["valor"] for r in em_rows if r["valor"] is not None), 2)
            por_autor, autor_incompleto = {}, set()
            for r in em_rows:
                au = r["pessoa"] or "Sem informação"
                por_autor[au] = round(por_autor.get(au, 0.0) + (r["valor"] or 0), 2)
                if r["valor"] is None:
                    autor_incompleto.add(au)
            emendas_ano = {
                "total_pago": None if sem_valor else conhecido,
                "total_conhecido": conhecido,
                "registros_sem_valor": sem_valor,
                "total_parcial": bool(sem_valor),
                "registros": len(em_rows),
                "por_autor": sorted([{"autor": k, "valor": None if k in autor_incompleto else v,
                                      "valor_conhecido": v} for k, v in por_autor.items()],
                                    key=lambda x: -x["valor_conhecido"]),
                "itens": [{"id": r["id"], "autor": r["pessoa"], "favorecido": r["orgao"],
                           "valor": r["valor"], "acao": json.loads(r["dados"]).get("acao")} for r in em_rows[:25]],
            }

    diferenca = None
    if cidade and len(cidade["meses_comuns"]) == 12 and "pago" in atual:
        diferenca = round(atual["pago"]["medida"] - cidade["totais"]["pago"], 2)
    repasses = cidade["repasses_correntes"] if cidade else None
    conferencia = {}
    if repasses and len(repasses["meses"]) == 12:
        for k, tce in repasses["totais"].items():
            conta = "uniao_corrente" if k == "total" else k
            if conta in atual:
                conferencia[conta] = round(atual[conta]["medida"] - tce["entradas"], 2)
    return {
        "diferenca_repasses_dca_menos_entradas_tce": conferencia,
        "municipio_ibge": "3553807", "ano": ano, "anos": sorted(anos, reverse=True),
        "moeda": "BRL", "populacao": pop,
        "ipca_ano": ipca_ano, "ipca_anterior": ipca_ant, "inflacao_anual_pct": inflacao_pct,
        "grupos": grupos, "contas": atual,
        "autonomia_e_investimentos": autonomia,
        "funcoes_pagas": funcoes_pagas,
        "fiscal": fiscal,
        "emendas_federais": emendas_ano,
        "diferenca_pago_dca_menos_tce": diferenca, "esgotamento": esgotamento(con),
        "metodo": "Despesas pagas por função e por natureza se sobrepõem. Pessoal inclui encargos. "
                  "Repasses correntes brutos antes das deduções, sem capital. "
                  "Variações nominais e reais (deflacionadas pelo IPCA médio anual, IBGE SIDRA 1737) sobre o ano anterior. "
                  "RGF (Poder Executivo) e RREO vêm do Siconfi. Ausência de dado não equivale a zero. "
                  "O último Censo disponível tem ano próprio.",
    }
