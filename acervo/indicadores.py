"""Recortes comparáveis para a página de serviços e a API."""
import datetime
import json
import re
from collections import defaultdict

from .temas import series
from .servicos import Atendimentos


def razao(valor, base):
    return round(valor / base, 2) if valor is not None and base else None


def indicadores(con, ano=None):
    if ano is not None and not re.fullmatch("[1-9][0-9]{3}", ano):
        raise ValueError("Ano inválido")
    contas = series(con, "tesouro_dca")
    escolas = series(con, "inep_escola")
    esgoto = series(con, "sinisa_esgoto")
    cargos = defaultdict(dict)
    saude = defaultdict(dict)
    for fonte, rid, dados in con.execute("""
            SELECT fonte, r.id, v.dados FROM registros r JOIN versoes v USING(hash)
            WHERE fonte IN ('prefeitura_cargos','sus_atendimentos') AND removido=0 ORDER BY r.data"""):
        d = json.loads(dados)
        if fonte == "prefeitura_cargos":
            cargos[d["competencia"]][d["indicador"]] = {
                "registro": rid, "servidores": d["medida"], "vinculos": d["vinculos"]}
        else:
            saude[d["competencia"]][d["indicador"]] = {
                "registro": rid, "nome": d["conta"], "quantidade": d["medida"]}
    anos = sorted(set(contas) | set(escolas) | set(esgoto) |
                  {m[:4] for m in (*cargos, *saude)}, reverse=True)
    ano = ano or max(contas, default=anos[0] if anos else str(datetime.date.today().year))
    historia = []
    for a in anos:
        escola = escolas.get(a, {})
        def soma(chaves):
            if all(k in escola for k in chaves):
                return sum(escola[k]["medida"] for k in chaves)
        infantil = soma(["creche", "pre"])
        iniciais = soma([f"ano{i}" for i in range(1, 6)])
        despesas = {k: contas[a][k] for k in ("pessoal", "saude", "saude_301", "educacao_365",
                                              "educacao_361", "saneamento") if k in contas.get(a, {})}
        def pago(k):
            return despesas.get(k, {}).get("medida")
        meses = [m for m in saude if m.startswith(a+"-")]
        producao = {}
        for cod in Atendimentos.codigos:
            if meses and all(cod in saude[m] for m in meses):
                producao[cod] = sum(saude[m][cod]["quantidade"] for m in meses)
        consultas = producao.get("0301010064") if len(meses) == 12 else None
        ref = max((m for m in cargos if m.startswith(a+"-")), default=None)
        historia.append({
            "ano": a, "pagamentos": despesas, "folha": ref,
            "quadro": cargos.get(ref, {}).get("total"),
            "matriculas_infantil": infantil, "matriculas_1_a_5": iniciais,
            "ideb_1_a_5": escola.get("ideb", {}).get("medida"),
            "infantil_por_matricula": razao(pago("educacao_365"), infantil),
            "meses_sus": meses, "procedimentos": producao,
            "atencao_basica_por_consulta_primaria": razao(pago("saude_301"), consultas),
            "sinisa": esgoto.get(a, {}),
        })
    folha = max((m for m in cargos if m.startswith(ano+"-")), default=None)
    return {"ano": ano, "anos": anos, "municipio_ibge": "3553807", "moeda": "BRL",
            "serie": historia, "escola": escolas.get(ano, {}),
            "folhas": {m: dados for m, dados in cargos.items() if m.startswith(ano+"-")},
            "ultima_folha_ano": folha, "sus": {m: saude[m] for m in saude if m.startswith(ano+"-")},
            "metodo": [
                "Folha da Prefeitura por ID ativo no fim do mês. Uma pessoa pode ter vários cargos. "
                "A despesa municipal de pessoal inclui encargos e outros órgãos, sem média salarial.",
                "Pagamentos da subfunção 365 divididos pelas matrículas municipais em creche e pré-escola. "
                "A subfunção 361 cobre todo o fundamental e o Ideb municipal apenas os anos iniciais.",
                "SIA/SUS por local e mês de processamento. Procedimentos aprovados, não pacientes únicos. "
                "Os seis meses mais recentes podem mudar. Razão anual da subfunção 301 por consulta médica "
                "primária somente com 12 meses. A rubrica financia outros serviços e a produção pode "
                "incluir outros prestadores. O quociente não mede custo unitário.",
                "SINISA por ano de referência. As despesas do prestador são distintas dos pagamentos públicos. "
                "Ausência de conta significa dado indisponível. Valores nominais em reais.",
            ]}
