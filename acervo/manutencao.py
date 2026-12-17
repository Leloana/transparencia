"""Diagnóstico dos dados já guardados, depois das correções das reviews de 16/12/2026.

Por padrão só LÊ o banco (abre em modo somente leitura) e imprime um relatório em JSON. Não altera nada.

  python3 -m acervo.manutencao                       # relatório completo (sem reler os arquivos brutos)
  python3 -m acervo.manutencao --banco /tmp/copia.db # roda numa cópia
  python3 -m acervo.manutencao --aplicar-busca       # refaz a coluna de busca: CPF mascarado e números N/AAAA

O que o relatório responde:
  cadeia          a cadeia de execuções e o estado atual de cada registro conferem com os eventos selados?
  privacidade     quantos registros e versões guardam um CPF completo (o site e a API já mascaram na saída)
  remocoes        coletas antigas que removeram metade ou mais de um período (a proteção antiga não pegava
                  períodos com menos de 10 itens): conferir na origem se a remoção foi legítima
  tce_linhagem    empenhos do TCE em que um registro foi removido e outro do mesmo empenho/evento/mês entrou
                  (provável correção de data ou valor na origem)
  aditivos        termos aditivos guardados no escopo do ano do contrato e com data de outro ano
                  (o painel /compras já conta pelo ano do termo; os registros não precisam mudar)
  pncp_itens      itens coletados no formato antigo, que guardava só o primeiro resultado: recoletar
  datas           registros cuja data pode ter sido preenchida por suposição pelo código antigo

--aplicar-busca reescreve só a coluna registros.busca (texto de pesquisa, fora da cadeia de auditoria),
trocando CPFs completos pela forma mascarada e acrescentando os números de processo no formato
#N/AAAA# (para 83/2021, 083/2021 e 83/21 se acharem). Não toca em versões, eventos, execuções nem arquivos brutos,
então /api/auditoria/verificar continua ok. Faça uma cópia do banco antes. Para desfazer, restaure a cópia.
As versões antigas continuam com o CPF no banco (o site não as mostra sem máscara): apagar isso do histórico
exige um mecanismo de redação auditada, descrito no TODO.md, e não é feito por este script.
"""
import argparse
import json
import sqlite3
import sys
from collections import Counter, defaultdict

from . import banco
from .coletar import texto_busca
from .privacidade import CAMPOS_URL, mascarar_obj, tem_cpf


def abrir(caminho, escrita=False):
    if escrita:
        con = sqlite3.connect(caminho, timeout=60)
    else:
        con = sqlite3.connect(f"file:{caminho}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    return con


def _campos_com_cpf(d, prefixo=""):
    out = []
    if isinstance(d, dict):
        for k, v in d.items():
            if k not in CAMPOS_URL:
                out += _campos_com_cpf(v, f"{prefixo}{k}.")
    elif isinstance(d, list):
        for v in d:
            out += _campos_com_cpf(v, prefixo)
    elif tem_cpf(d):
        out.append(prefixo.rstrip("."))
    return out


def privacidade(con):
    por_fonte, campos, chaves, busca = Counter(), Counter(), Counter(), 0
    exemplos = defaultdict(list)
    for r in con.execute("SELECT r.id, r.fonte, r.chave, r.busca, v.dados FROM registros r JOIN versoes v ON v.hash=r.hash"):
        cs = _campos_com_cpf(json.loads(r["dados"]))
        if cs:
            por_fonte[r["fonte"]] += 1
            campos.update(f"{r['fonte']}.{c}" for c in set(cs))
            if len(exemplos[r["fonte"]]) < 5:
                exemplos[r["fonte"]].append(r["id"])
        if tem_cpf(r["chave"]):
            chaves[r["fonte"]] += 1
        if tem_cpf(r["busca"]):
            busca += 1
    versoes = sum(1 for (d,) in con.execute("SELECT dados FROM versoes") if _campos_com_cpf(json.loads(d)))
    return {"registros_com_cpf_na_versao_atual": dict(por_fonte), "campos": dict(campos.most_common()),
            "ids_de_exemplo": dict(exemplos), "chaves_com_cpf": dict(chaves),
            "registros_com_cpf_na_busca": busca, "versoes_com_cpf_no_historico": versoes,
            "situacao": "O site e a API mascaram na saída; novas coletas já gravam mascarado. "
                        "A busca por CPF completo é recusada. Use --aplicar-busca para limpar a coluna de busca."}


def remocoes(con):
    """Coletas que removeram metade ou mais dos itens de um período."""
    removidos = defaultdict(int)
    for eid, fonte, escopo in con.execute(
            "SELECT e.execucao_id, r.fonte, r.escopo FROM eventos e JOIN registros r ON r.id=e.registro_id "
            "WHERE e.tipo='removido'"):
        removidos[(eid, fonte, escopo)] += 1
    out = []
    for (eid, fonte, escopo), n in sorted(removidos.items()):
        # ativos no período logo antes da execução: os que entraram antes dela e ainda não tinham sido removidos
        antes = con.execute(
            "SELECT COUNT(*) FROM registros r WHERE r.fonte=? AND r.escopo=? AND r.primeira_execucao < ? "
            "AND NOT EXISTS (SELECT 1 FROM eventos e WHERE e.registro_id=r.id AND e.tipo='removido' AND e.execucao_id < ?)",
            (fonte, escopo, eid, eid)).fetchone()[0]
        if antes and n * 2 >= antes:
            out.append({"execucao": eid, "fonte": fonte, "escopo": escopo, "removidos": n, "ativos_antes": antes})
    return {"execucoes_suspeitas": out,
            "como_conferir": "Abra /atualizacoes/<execucao>?tipo=removido e confira os itens na origem. Se a origem "
                             "ainda publica os itens, recolete o período: ./coletar.sh --fontes <fonte> --escopos <escopo>"}


def tce_linhagem(con):
    grupos = defaultdict(lambda: [0, 0])
    for chave, removido in con.execute("SELECT chave, removido FROM registros WHERE fonte='tce_despesas'"):
        partes = chave.split("|")
        if len(partes) >= 6:
            grupos["|".join(partes[:4])][1 if removido else 0] += 1
    pares = [k for k, (ativos, rem) in grupos.items() if ativos and rem]
    return {"empenhos_com_registro_removido_e_novo": len(pares), "exemplos": pares[:10],
            "situacao": "Os dois registros ficam guardados. /registro/<id> e /api/registros/<id> agora listam os "
                        "relacionados do mesmo empenho, evento e mês."}


def aditivos(con):
    n, ex = 0, []
    for rid, escopo, data in con.execute("SELECT id, escopo, data FROM registros WHERE fonte='pncp_aditivos' AND removido=0"):
        if data and escopo[:4] != data[:4]:
            n += 1
            if len(ex) < 10:
                ex.append({"id": rid, "escopo": escopo, "data": data})
    return {"termos_em_escopo_de_outro_ano": n, "exemplos": ex}


def pncp_itens(con):
    antigos = con.execute(
        "SELECT COUNT(*) FROM registros r JOIN versoes v USING(hash) WHERE r.fonte='pncp_itens' AND r.removido=0 "
        "AND json_extract(v.dados,'$.tem_resultado') AND json_extract(v.dados,'$.resultados') IS NULL").fetchone()[0]
    return {"itens_no_formato_antigo_com_resultado": antigos,
            "acao": "Se houver: ./coletar.sh --fontes pncp_itens --desde 2023 (reconta todos os resultados de cada item). "
                    "Depois confira itens_resumo.compras_que_nao_fecham em /api/compras."}


def datas(con):
    q = lambda sql: con.execute(sql).fetchone()[0]
    return {
        "concursos_em_1_de_janeiro": q("SELECT COUNT(*) FROM registros WHERE fonte='prefeitura_concursos' AND data LIKE '%-01-01'"),
        "camara_proposicoes_em_1_de_janeiro": q(
            "SELECT COUNT(*) FROM registros WHERE fonte='camara_proposicoes' AND data LIKE '%-01-01' "
            "AND chave NOT LIKE 'ver-%'"),
        "pncp_itens_no_dia_1_da_competencia": q(
            "SELECT COUNT(*) FROM registros r JOIN versoes v USING(hash) WHERE r.fonte='pncp_itens' "
            "AND r.data = json_extract(v.dados,'$.competencia') || '-01'"),
        "nota": "Parte pode ser data real. As novas coletas deixam a data vazia quando a origem não traz data válida; "
                "os períodos recoletados se corrigem sozinhos.",
    }


def aplicar_busca(con, simular):
    """Refaz registros.busca a partir da versão atual de cada item: CPF mascarado e números de processo
    normalizados (#83/2021#), como as coletas novas gravam."""
    trocas = []
    for rid, busca, dados in con.execute("SELECT r.id, r.busca, v.dados FROM registros r JOIN versoes v ON v.hash=r.hash"):
        nova = texto_busca(mascarar_obj(json.loads(dados)))
        if nova != busca:
            trocas.append((nova, rid))
    if not simular and trocas:
        with con:
            con.executemany("UPDATE registros SET busca=? WHERE id=?", trocas)
    return {"registros_alterados" if not simular else "registros_que_seriam_alterados": len(trocas)}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--banco", default=str(banco.ARQUIVO_BANCO))
    ap.add_argument("--brutos", action="store_true", help="na verificação, reler também os arquivos brutos (lento)")
    ap.add_argument("--aplicar-busca", action="store_true",
                    help="grava a máscara de CPF na coluna registros.busca (única alteração que este script faz)")
    a = ap.parse_args(argv)
    con = abrir(a.banco)
    relatorio = {
        "banco": a.banco,
        "cadeia": banco.verificar_cadeia(con, conferir_brutos=a.brutos),
        "privacidade": privacidade(con),
        "remocoes": remocoes(con),
        "tce_linhagem": tce_linhagem(con),
        "aditivos": aditivos(con),
        "pncp_itens": pncp_itens(con),
        "datas": datas(con),
    }
    con.close()
    if a.aplicar_busca:
        con = abrir(a.banco, escrita=True)
        relatorio["busca"] = aplicar_busca(con, simular=False)
        con.close()
    else:
        con = abrir(a.banco)
        relatorio["busca"] = aplicar_busca(con, simular=True)
        con.close()
    print(json.dumps(relatorio, ensure_ascii=False, indent=2))
    return 0 if relatorio["cadeia"]["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
