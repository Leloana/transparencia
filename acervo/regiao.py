"""Comparações regionais no mesmo ano e com denominadores explícitos."""
import json
import re
from collections import defaultdict

from .fontes import VIZINHOS
from .indicadores import razao

CIDADES = {"3553807": "Taquarituba", **VIZINHOS}
METRICAS = {
    "habitantes": ("População", "pessoas"),
    "infantil": ("Creche e pré-escola municipais", "matrículas"),
    "infantil_por_matricula": ("Educação infantil por matrícula", "R$"),
    "iniciais": ("1º ao 5º ano na rede municipal", "matrículas"),
    "ideb": ("Ideb municipal dos anos iniciais", "pontos"),
    "educacao_hab": ("Educação por habitante", "R$"),
    "saude_hab": ("Saúde por habitante", "R$"),
    "consultas": ("Consultas médicas em atenção primária", "procedimentos"),
    "consultas_mil": ("Consultas primárias por mil habitantes", "procedimentos"),
    "pessoal_hab": ("Pessoal e encargos por habitante", "R$"),
    "uniao_corrente_hab": ("Repasses correntes brutos da União por habitante", "R$"),
    "IES0001": ("População com rede de esgoto", "%"),
    "IES2004": ("Tratamento do esgoto coletado", "%"),
    "IFE2005": ("Exploração do esgoto por economia ativa", "R$/ano"),
}


def comparacao(con, ano=None):
    if ano is not None and not re.fullmatch("[1-9][0-9]{3}", ano):
        raise ValueError("Informe um ano de quatro dígitos")
    anos = [r[0] for r in con.execute("""
        SELECT DISTINCT substr(data,1,4) AS ano FROM registros WHERE removido=0
        AND fonte IN ('tesouro_dca','sus_atendimentos','sinisa_esgoto','inep_escola','regiao')
        ORDER BY ano DESC""")]
    ultimo = con.execute("SELECT max(escopo) FROM registros WHERE fonte='tesouro_dca' AND removido=0").fetchone()[0]
    ano = ano or ultimo or (anos[0] if anos else None)
    valores = defaultdict(dict)
    ids = defaultdict(dict)
    consultas = defaultdict(dict)
    for rid, texto in con.execute("""
        SELECT r.id,v.dados FROM registros r JOIN versoes v USING(hash)
        WHERE r.removido=0 AND r.data BETWEEN ? AND ?
          AND r.fonte IN ('tesouro_dca','ibge_cidade','inep_escola','sus_atendimentos','sinisa_esgoto','regiao')
        ORDER BY r.data, r.id""", (f"{ano}-01-01", f"{ano}-12-31")):
        d = json.loads(texto)
        cod = d.get("municipio_ibge", "3553807")
        indicador = d["indicador"]
        if indicador == "0301010064":
            consultas[cod][d["competencia"]] = d["medida"]
            indicador = indicador + "-" + d["competencia"]
        elif "competencia" in d:
            continue
        valores[cod][indicador] = d["medida"]
        ids[cod][indicador] = rid

    # O período de Taquarituba é fixo para a linha inteira. Uma lacuna em
    # um vizinho retira apenas aquela célula, sem encurtar a série dos demais.
    meses = sorted(consultas["3553807"])
    cidades = []
    for cod, nome in CIDADES.items():
        v = valores[cod]
        pop = v.get("censo") or v.get("estimativa")
        def soma(chaves):
            if all(k in v for k in chaves):
                return sum(v[k] for k in chaves)
        infantil = soma(("creche", "pre"))
        n = sum(consultas[cod][m] for m in meses) if meses and set(meses) <= consultas[cod].keys() else None
        dados = {"habitantes": pop, "infantil": infantil,
                 "infantil_por_matricula": razao(v.get("educacao_365"), infantil),
                 "iniciais": soma([f"ano{i}" for i in range(1, 6)]), "ideb": v.get("ideb"),
                 "consultas": n, "consultas_mil": razao(n*1000, pop) if n is not None else None}
        for k in ("saude", "educacao", "pessoal", "uniao_corrente"):
            dados[k+"_hab"] = razao(v.get(k), pop)
        for k in ("IES0001", "IES2004", "IFE2005"):
            dados[k] = v.get(k)
        cidades.append({"municipio_ibge": cod, "nome": nome, "indicadores": dados,
                        "registros": ids[cod], "valores_origem": v,
                        "meses_disponiveis": sorted(consultas[cod])})
    return {"ano": ano, "anos": anos, "municipios": cidades, "meses_sus_referencia": meses,
            "metricas": {k: {"nome": n, "unidade": u} for k, (n, u) in METRICAS.items()},
            "metodo": "Mesmo ano de referência. Gastos pagos em reais nominais. População do IBGE "
                      "sem interpolação. Educação infantil usa a subfunção 365 e matrículas municipais. "
                      "Consultas aprovadas por local de atendimento nos meses de Taquarituba. Só entram cidades com lançamentos em todos esses meses. "
                      "A oferta regional pode atrair moradores de fora. Diferenças de rede e de serviços "
                      "impedem interpretar gastos isolados como medidas de eficiência."}
