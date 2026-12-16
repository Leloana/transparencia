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


def temas(con, ano=None):
    if ano is not None and not re.fullmatch("[1-9][0-9]{3}", ano):
        raise ValueError("Informe um ano com quatro algarismos")
    anos = series(con, "tesouro_dca")
    ano = ano or max(anos, default=None)
    atual = anos.get(ano, {})
    anterior = anos.get(str(int(ano) - 1), {}) if ano else {}
    cidade = painel(con, ano) if atual else None
    pop = cidade["populacao"] if cidade else None
    grupos = {}
    for chave, (nome, base) in GRUPOS.items():
        valor = atual.get(chave, {}).get("medida")
        antes = anterior.get(chave, {}).get("medida")
        total = atual.get(base, {}).get("medida")
        partes = DETALHES.get(chave, [k for k in atual if k.startswith(chave + "_")])
        grupos[chave] = {
            "titulo": nome, "valor": valor, "base": base,
            "percentual": percentual(valor, total),
            "por_habitante": round(valor / pop, 2) if pop and valor is not None else None,
            "anterior": antes,
            "variacao_pct": percentual(valor - antes, antes) if valor is not None and antes else None,
            "detalhes": [k for k in partes if k in atual],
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
        "moeda": "BRL", "populacao": pop, "grupos": grupos, "contas": atual,
        "diferenca_pago_dca_menos_tce": diferenca, "esgotamento": esgotamento(con),
        "metodo": "Despesas pagas por função e por natureza se sobrepõem. Pessoal inclui encargos. "
                  "Repasses correntes brutos antes das deduções, sem capital. "
                  "Variações nominais sobre o ano anterior. Ausência de dado não equivale a zero. "
                  "O último Censo disponível tem ano próprio.",
    }
