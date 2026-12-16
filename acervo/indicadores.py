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
    agua = series(con, "sinisa_agua")
    residuos = series(con, "sinisa_residuos")
    drenagem = series(con, "sinisa_drenagem")
    domicilios = series(con, "ibge_domicilios")
    pnae = series(con, "fnde_pnae")
    pnate = series(con, "fnde_pnate")
    cargos = defaultdict(dict)
    camara_cargos = defaultdict(dict)
    saude = defaultdict(dict)
    for fonte, rid, dados in con.execute("""
            SELECT fonte, r.id, v.dados FROM registros r JOIN versoes v USING(hash)
            WHERE fonte IN ('prefeitura_cargos','camara_cargos','sus_atendimentos') AND removido=0 ORDER BY r.data"""):
        d = json.loads(dados)
        if fonte == "prefeitura_cargos":
            cargos[d["competencia"]][d["indicador"]] = {
                "registro": rid, "servidores": d["medida"], "vinculos": d["vinculos"]}
        elif fonte == "camara_cargos":
            camara_cargos[d["competencia"]][d["indicador"]] = {
                "registro": rid, "servidores": d["medida"], "vinculos": d["vinculos"]}
        else:
            saude[d["competencia"]][d["indicador"]] = {
                "registro": rid, "nome": d["conta"], "quantidade": d["medida"]}
    anos = sorted(set(contas) | set(escolas) | set(esgoto) | set(agua) | set(residuos) | set(drenagem) |
                  set(pnae) | set(pnate) | {m[:4] for m in (*cargos, *camara_cargos, *saude)}, reverse=True)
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
        ref_cam = max((m for m in camara_cargos if m.startswith(a+"-")), default=None)
        historia.append({
            "ano": a, "pagamentos": despesas, "folha": ref,
            "quadro": cargos.get(ref, {}).get("total"),
            "camara_folha": ref_cam,
            "camara_quadro": camara_cargos.get(ref_cam, {}).get("total"),
            "matriculas_infantil": infantil, "matriculas_1_a_5": iniciais,
            "ideb_1_a_5": escola.get("ideb", {}).get("medida"),
            "ideb_finais": escola.get("ideb_finais", {}).get("medida"),
            "ideb_medio": escola.get("ideb_medio", {}).get("medida"),
            "docentes_fund1_mun": escola.get("docentes_fund1_mun", {}).get("medida"),
            "docentes_medio": escola.get("docentes_medio", {}).get("medida"),
            "escolas_fund1_mun": escola.get("escolas_fund1_mun", {}).get("medida"),
            "escolas_medio": escola.get("escolas_medio", {}).get("medida"),
            "pnae": pnae.get(a, {}).get("pnae_total"),
            "pnate": pnate.get(a, {}).get("pnate_total"),
            "infantil_por_matricula": razao(pago("educacao_365"), infantil),
            "meses_sus": meses, "procedimentos": producao,
            "atencao_basica_por_consulta_primaria": razao(pago("saude_301"), consultas),
            "sinisa": esgoto.get(a, {}),
            "sinisa_agua": agua.get(a, {}),
            "sinisa_residuos": residuos.get(a, {}),
            "sinisa_drenagem": drenagem.get(a, {}),
        })
    folha = max((m for m in cargos if m.startswith(ano+"-")), default=None)
    ultimo_dom = max(domicilios) if domicilios else None

    # Snapshots exclusivos de Taquarituba (IEG-M, Proteção Social, Demografia, Economia, Câmara, Concursos)
    iegm_rows = {}
    for rid, texto in con.execute("""
            SELECT r.id, v.dados FROM registros r JOIN versoes v USING(hash)
            WHERE fonte='tce_iegm' AND removido=0 ORDER BY r.data DESC, r.id"""):
        d = json.loads(texto)
        if d.get("indicador") and d["indicador"] not in iegm_rows:
            iegm_rows[d["indicador"]] = {
                "registro": rid, "ano": d.get("ano"), "conta": d.get("conta"),
                "conceito": d.get("conceito"), "medida": d.get("medida"),
            }

    mds_meses = defaultdict(dict)
    mds_equip = []
    for rid, chave, texto in con.execute("""
            SELECT r.id, r.chave, v.dados FROM registros r JOIN versoes v USING(hash)
            WHERE fonte='mds_protecao' AND removido=0 ORDER BY r.data"""):
        d = json.loads(texto)
        if chave.startswith("equip-"):
            mds_equip.append({"registro": rid, "tipo": d.get("tipo_equipamento"),
                              "nome": d.get("titulo"), "bairro": d.get("bairro")})
        elif d.get("competencia") and d.get("indicador"):
            mds_meses[d["competencia"]][d["indicador"]] = {
                "registro": rid, "conta": d.get("conta"), "medida": d.get("medida"), "unidade": d.get("unidade")}
    ult_mds = max(mds_meses) if mds_meses else None
    mds_ultimos = {}
    for comp in sorted(mds_meses, reverse=True):
        for k, v in mds_meses[comp].items():
            if k not in mds_ultimos:
                mds_ultimos[k] = {"competencia": comp, **v}
    protecao_social = ({
        "competencia": ult_mds, "indicadores": mds_ultimos,
        "equipamentos": mds_equip, "total_equipamentos": len(mds_equip),
    } if ult_mds or mds_equip else None)

    dem_ser = series(con, "ibge_demografia")
    dem_ano = max(dem_ser) if dem_ser else None
    demografia = {"ano": dem_ano, "dados": dem_ser[dem_ano]} if dem_ano else None

    eco_ser = series(con, "ibge_economia")
    eco_cempre = {}
    eco_pam = {}
    eco_ppm = {}
    for a_e in sorted(eco_ser, reverse=True):
        for k, v in eco_ser[a_e].items():
            if k.startswith("cempre_") and k not in eco_cempre:
                eco_cempre[k] = {"ano": a_e, **v}
            elif k.startswith("pam_") and k not in eco_pam:
                eco_pam[k] = {"ano": a_e, **v}
            elif k.startswith(("ppm_rebanhos_", "ppm_animal_")) and k not in eco_ppm:
                eco_ppm[k] = {"ano": a_e, **v}
    economia = ({"cempre": eco_cempre, "pam": eco_pam, "ppm": eco_ppm}
                if (eco_cempre or eco_pam or eco_ppm) else None)

    cam_vereadores, cam_tipos = [], defaultdict(int)
    for rid, texto in con.execute("""
            SELECT r.id, v.dados FROM registros r JOIN versoes v USING(hash)
            WHERE fonte='camara_proposicoes' AND removido=0 ORDER BY r.data DESC"""):
        d = json.loads(texto)
        tp = d.get("tipo_ato") or "Outro"
        if tp == "Vereador":
            cam_vereadores.append({"registro": rid, "nome": d.get("pessoa"), "partido": d.get("partido")})
        else:
            cam_tipos[f"{d.get('ano')}-{tp}"] += 1
    ref_cam_ult = max(camara_cargos) if camara_cargos else None
    camara = ({
        "vereadores": cam_vereadores,
        "por_ano_tipo": dict(sorted(cam_tipos.items(), reverse=True)),
        "ultima_folha": ref_cam_ult,
        "quadro_atual": camara_cargos.get(ref_cam_ult, {}).get("total") if ref_cam_ult else None,
    } if (cam_vereadores or cam_tipos or ref_cam_ult) else None)

    conc_por_ano = defaultdict(int)
    conc_lista = []
    for rid, texto in con.execute("""
            SELECT r.id, v.dados FROM registros r JOIN versoes v USING(hash)
            WHERE fonte='prefeitura_concursos' AND removido=0 ORDER BY r.data DESC"""):
        d = json.loads(texto)
        conc_por_ano[str(d.get("ano"))] += 1
        if len(conc_lista) < 12:
            conc_lista.append({"registro": rid, "ano": d.get("ano"), "titulo": d.get("titulo"), "data": d.get("data")})
    concursos = ({"total": sum(conc_por_ano.values()), "por_ano": dict(sorted(conc_por_ano.items(), reverse=True)),
                  "recentes": conc_lista} if conc_lista else None)

    return {"ano": ano, "anos": anos, "municipio_ibge": "3553807", "moeda": "BRL",
            "serie": historia, "escola": escolas.get(ano, {}),
            "domicilios": {"ano": ultimo_dom, "dados": domicilios[ultimo_dom]} if ultimo_dom else None,
            "iegm": iegm_rows or None,
            "protecao_social": protecao_social,
            "demografia": demografia,
            "economia": economia,
            "camara": camara,
            "concursos": concursos,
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
