"""Atualiza somente o trecho de cobertura do TODO a partir do SQLite local."""
import json
from collections import defaultdict
from pathlib import Path

from . import banco
from .regiao import CIDADES

ARQUIVO = Path(__file__).resolve().parent.parent / "TODO.md"
INICIO = "<!-- cobertura:inicio -->"
FIM = "<!-- cobertura:fim -->"
ITENS = [
    ("ibge_cidade", "censo", "População do Censo"),
    ("ibge_cidade", "estimativa", "Estimativas populacionais"),
    ("ibge_cidade", "pib", "PIB municipal"),
    ("tesouro_dca", "pago", "Pagamentos anuais da DCA"),
    ("tesouro_dca", "saude", "Saúde paga por ano"),
    ("tesouro_dca", "educacao", "Educação paga por ano"),
    ("tesouro_dca", "pessoal", "Pessoal e encargos por ano"),
    ("tesouro_dca", "saneamento", "Pagamento na função saneamento"),
    ("tesouro_dca", "uniao_corrente", "Transferências correntes da União"),
    ("tesouro_dca", "fpm", "FPM bruto"),
    ("tesouro_dca", "sus", "Transferências correntes do SUS"),
    ("tesouro_dca", "fnde", "Transferências correntes do FNDE"),
    ("tesouro_dca", "uniao_capital", "Transferências de capital da União"),
    ("tesouro_fiscal", "dtp_pct_rcl", "Despesa com pessoal LRF e dívida (RGF)"),
    ("tesouro_fiscal", "rreo_despesa_empenhada", "Orçamento previsto e executado (RREO)"),
    ("tce_receitas", None, "Arrecadação mensal por rubrica"),
    ("tce_despesas", None, "Eventos de despesa e fornecedores"),
    ("pncp_licitacoes", None, "Licitações e compras diretas do PNCP"),
    ("pncp_contratos", None, "Contratos do PNCP"),
    ("pncp_atas", None, "Atas de registro de preços do PNCP"),
    ("pncp_aditivos", None, "Termos aditivos do PNCP"),
    ("pncp_itens", None, "Itens e preços unitários do PNCP"),
    ("prefeitura_diario", None, "Diário Oficial Eletrônico"),
    ("prefeitura_licitacoes", None, "Licitações no portal municipal"),
    ("prefeitura_legislacao", None, "Leis, decretos e portarias municipais"),
    ("prefeitura_concursos", None, "Concursos e processos seletivos municipais"),
    ("camara_cargos", "total", "Servidores da Câmara Municipal por cargo"),
    ("camara_proposicoes", None, "Câmara Municipal · vereadores, pautas e proposições"),
    ("tce_iegm", "iEgm", "Índice de Efetividade da Gestão (IEG-M / TCE-SP)"),
    ("mds_protecao", "pbf_familias", "CadÚnico, Bolsa Família e BPC (MDS)"),
    ("ibge_demografia", "alfabetizacao_6794", "Demografia e alfabetização no Censo 2022"),
    ("ibge_economia", "cempre_2022_v706", "Empresas, emprego e agropecuária (IBGE)"),
    ("cgu_emendas", None, "Emendas parlamentares federais pagas (CGU)"),
    ("prefeitura_cargos", None, "Servidores e vínculos por cargo"),
    ("inep_escola", "creche", "Matrículas em creche"),
    ("inep_escola", "pre", "Matrículas na pré-escola"),
    ("inep_escola", ("ano1", "ano2", "ano3", "ano4", "ano5"), "Matrículas do 1º ao 5º ano municipal"),
    ("inep_escola", "ideb", "Ideb municipal dos anos iniciais"),
    ("inep_escola", "ideb_finais", "Ideb público dos anos finais"),
    ("inep_escola", "ideb_medio", "Ideb público do ensino médio"),
    ("inep_escola", ("docentes_creche_mun", "docentes_pre_mun", "docentes_fund1_mun", "docentes_medio"),
     "Docentes municipais (infantil/1º-5º) e ensino médio"),
    ("fnde_pnae", "pnae_total", "Repasses FNDE para alimentação escolar (PNAE)"),
    ("fnde_pnate", "pnate_total", "Repasses FNDE para transporte escolar (PNATE)"),
    ("sus_atendimentos", "0301010064", "Consultas médicas primárias"),
    ("sus_atendimentos", "0301010072", "Consultas médicas especializadas"),
    ("sus_atendimentos", "0301060061", "Urgência em atenção especializada"),
    ("sus_atendimentos", "0301060096", "Atendimento médico em pronto atendimento"),
    ("sus_cnes", "cnes_sus", "Estabelecimentos de saúde no CNES"),
    ("ibge_esgoto", "46290", "Esgotamento segundo os moradores do Censo"),
    ("ibge_domicilios", "agua_72144", "Abastecimento de água no Censo"),
    ("ibge_domicilios", "lixo_2520", "Coleta de lixo no Censo"),
    ("sinisa_esgoto", "IES0001", "População com rede de esgoto"),
    ("sinisa_esgoto", "IES2004", "Tratamento do esgoto coletado"),
    ("sinisa_esgoto", ("IFE2002", "IFE2005"), "Despesas de esgoto por m³ e por economia"),
    ("sinisa_agua", "IAG0001", "População total com rede de água (SINISA)"),
    ("sinisa_agua", "IAG2013", "Perdas de água na distribuição (SINISA)"),
    ("sinisa_residuos", "IRS0001", "Coleta domiciliar de resíduos (SINISA)"),
    ("sinisa_residuos", "IRS0005", "Coleta seletiva de resíduos (SINISA)"),
    ("sinisa_residuos", "IFR2002", "Despesa de manejo de resíduos por habitante (SINISA)"),
    ("sinisa_drenagem", "IAP0001", "Drenagem e manejo de águas pluviais (SINISA)"),
]


def cobertura(con):
    datas = defaultdict(set)
    quantidades = defaultdict(int)
    for fonte, data, texto, n in con.execute("""
        SELECT r.fonte, substr(r.data,1,7),
               CASE WHEN r.fonte IN ('regiao','ibge_cidade','tesouro_dca','tesouro_fiscal',
                    'inep_escola','fnde_pnae','fnde_pnate','sus_atendimentos','sus_cnes',
                    'ibge_esgoto','ibge_domicilios','ibge_demografia','ibge_economia',
                    'sinisa_esgoto','sinisa_agua','sinisa_residuos','sinisa_drenagem',
                    'tce_iegm','mds_protecao','camara_cargos','itai_diario','itai_licitacoes')
                    THEN v.dados END AS detalhe,
               COUNT(*)
        FROM registros r JOIN versoes v USING(hash)
        WHERE r.removido=0 GROUP BY r.fonte,substr(r.data,1,7),detalhe"""):
        d = json.loads(texto) if texto else {}
        cod = d.get("municipio_ibge") or "3553807"
        quantidades[cod] += n
        if data:
            ind = d.get("indicador")
            if fonte == "regiao":
                origem = d["origem"]
                if origem == "cgu_emendas":
                    ind = None
                elif origem == "tce_resumo":
                    if ind == "tce_receita_liquida":
                        origem, ind = "tce_receitas", None
                    elif ind == "tce_pago":
                        origem, ind = "tce_despesas", None
            elif fonte == "itai_diario":
                origem, ind = "prefeitura_diario", None
            elif fonte == "itai_licitacoes":
                origem, ind = "prefeitura_licitacoes", None
            else:
                origem = fonte
            datas[cod, origem, ind].add(data)
    ultimo = con.execute("SELECT max(id) FROM execucoes").fetchone()[0]
    if not ultimo or not quantidades:
        raise ValueError("Banco vazio. Checklist preservado.")
    linhas = [f"Posição do banco local até a execução {ultimo}. "
              "As datas são competências encontradas, não datas de coleta."]
    for cod, cidade in CIDADES.items():
        n = f"{quantidades[cod]:,}".replace(",", ".")
        linhas.extend(["", f"### {cidade} · IBGE {cod}", "", f"{n} registros ativos.", ""])
        for fonte, k, nome in ITENS:
            chaves = k if isinstance(k, tuple) else (k,)
            meses = sorted(set.intersection(*(datas[cod, fonte, x] for x in chaves)))
            if not meses:
                linhas.append(f"- [ ] {nome}")
                continue
            if fonte.startswith(("tce_", "pncp_", "sus_atend", "prefeitura_", "cgu_")):
                periodo = ", ".join(meses) if len(meses) <= 6 else (
                    f"{len(meses)} meses entre {meses[0]} e {meses[-1]}")
            else:
                anos = sorted({m[:4] for m in meses})
                periodo = ", ".join(anos)
            linhas.append(f"- [x] {nome} · {periodo}")
    return "\n".join(linhas)


def main():
    if not banco.ARQUIVO_BANCO.is_file():
        raise SystemExit("Sem banco local. Checklist preservado.")
    original = ARQUIVO.read_text(encoding="utf-8")
    antes, restante = original.split(INICIO)
    _, depois = restante.split(FIM)
    con = banco.conectar(somente_leitura=True)
    try:
        con.execute("BEGIN")
        trecho = cobertura(con)
    finally:
        con.close()
    novo = antes + INICIO + "\n\n" + trecho + "\n\n" + FIM + depois
    if novo != original:
        temporario = ARQUIVO.with_suffix(".md.tmp")
        temporario.write_text(novo, encoding="utf-8")
        temporario.replace(ARQUIVO)


if __name__ == "__main__":
    main()
