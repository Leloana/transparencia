"""Fontes acrescentadas depois da primeira carga: obras acompanhadas pelo TCE-SP e transferências
federais registradas no Transferegov. Mesma interface das demais (ver acervo/fontes.py)."""
import hashlib
import json
import re

from .novas_fontes import baixar_url, formatar_cnpj, limpar_texto, mascarar_cpf, numerar_repetidas

# CNPJ de cada Prefeitura, conferido em /api/pncp/v1/orgaos/<cnpj> do PNCP.
CNPJ_MUNICIPIO = {
    "3553807": "46634218000107",   # Taquarituba
    "3521804": "46634200000105",   # Itaí
    "3515400": "46223707000168",   # Fartura
    "3553005": "46223723000150",   # Taguaí
}


def _documento(doc):
    d = "".join(c for c in str(doc or "") if c.isdigit())
    if len(d) == 14:
        return formatar_cnpj(d)
    return mascarar_cpf(d) if len(d) == 11 else None


class TCEObras:
    """Obras em execução, atrasadas ou paralisadas, na lista do Painel de Obras do TCE-SP."""

    ibge = "3553807"
    municipio = "Taquarituba"
    id = "tce_obras"
    nome = "Obras em andamento, atrasadas ou paralisadas (TCE-SP)"
    descricao = ("Contratos de obra que os órgãos do município declararam ao TCE-SP, com situação (no prazo, atrasada "
                 "ou paralisada), contratada e valor do ajuste. É um retrato da data-base do painel: obra que sai da "
                 "lista aparece aqui como removida na origem, o que em geral indica conclusão. A data do registro é "
                 "1º de janeiro do ano do contrato.")
    publicador = "Tribunal de Contas do Estado de São Paulo (TCE-SP)"
    periodicidade = "A cada nova data-base do painel (algumas vezes por ano)"
    painel = "https://paineldeobras.tce.sp.gov.br/"
    # Consultas que o próprio painel público faz, com o acesso anônimo que ele dá a qualquer visitante.
    cda = ("https://paineldeobras.tce.sp.gov.br/pentaho/plugin/cda/api/doQuery?path=/public/Obra/painel_obras.cda"
           "&userid=anony&password=zero&dataAccessId=")
    COLUNAS = ["ds_municipio", "ds_situacao", "esfera", "vl_ajuste", "nome", "doc", "ds_entidade", "ano_ajuste",
               "objeto_ajuste"]
    SITUACOES = {"Em execução - no prazo", "Em execução - atrasada", "Paralisada"}

    def escopos_padrao(self, hoje, desde=None):
        return ["atual"]

    def url(self, periodo):
        return (f"{self.cda}obrasTabela&parampPeriodo={periodo}&parampMunicipio={self.ibge}&parampSituacao=-1"
                "&parampFonteRecurso=-1&parampContratante=-1&parampContratado=-1")

    def baixar(self, escopo):
        periodos = json.loads(baixar_url(self.cda + "selPeriodo", timeout=90).decode("utf-8"))
        linhas = periodos.get("resultset") or []
        if not linhas:
            raise ValueError("Painel de Obras sem data-base publicada")
        pid, descricao = linhas[0][0], linhas[0][1]
        tabela = json.loads(baixar_url(self.url(pid), timeout=90).decode("utf-8"))
        return json.dumps({"periodo": pid, "data_base": descricao, "tabela": tabela},
                          ensure_ascii=False).encode("utf-8")

    def limpar(self, escopo, bruto):
        j = json.loads(bruto.decode("utf-8"))
        tabela = j.get("tabela") or {}
        colunas = [m.get("colName") for m in tabela.get("metadata") or []]
        if colunas != self.COLUNAS:
            raise ValueError(f"Formato inesperado no Painel de Obras: colunas {colunas}")
        m = re.search(r"(\d{2})/(\d{2})/(\d{4})", j.get("data_base") or "")
        if not m:
            raise ValueError(f"Data-base do Painel de Obras em formato inesperado: {j.get('data_base')}")
        base = f"{m.group(3)}-{m.group(2)}-{m.group(1)}"
        linhas = tabela.get("resultset") or []
        # O CDA do Pentaho informa quantas linhas a consulta tem: resposta cortada não passa.
        anunciado = (tabela.get("queryInfo") or {}).get("totalRows")
        if anunciado not in (None, "") and int(anunciado) != len(linhas):
            raise ValueError(f"Painel de Obras anunciou {anunciado} linhas e entregou {len(linhas)}")
        itens = []
        for linha in linhas:
            if not isinstance(linha, list) or len(linha) != len(colunas):
                raise ValueError(f"Painel de Obras: linha com {len(linha) if isinstance(linha, list) else '?'} "
                                 f"colunas, esperadas {len(colunas)}")
            r = dict(zip(colunas, linha))
            situacao = limpar_texto(r["ds_situacao"])
            if situacao not in self.SITUACOES:
                raise ValueError(f"Situação desconhecida no Painel de Obras: {situacao}")
            ano = int(r["ano_ajuste"])
            objeto = limpar_texto(r["objeto_ajuste"])
            contratada = limpar_texto(r["nome"])
            # A consulta não traz identificador da obra. A chave junta o que não muda quando a situação muda.
            marca = json.dumps([r["doc"], r["ds_entidade"], ano, r["objeto_ajuste"], r["vl_ajuste"]],
                               ensure_ascii=False, sort_keys=True)
            chave = f"{ano}-{hashlib.sha256(marca.encode('utf-8')).hexdigest()[:16]}"
            itens.append((chave, {
                "data": f"{ano}-01-01",
                "ano_contrato": ano,
                "valor": r["vl_ajuste"],
                "orgao": limpar_texto(r["ds_entidade"]),
                "pessoa": contratada,
                "titulo": f"{situacao} · {(objeto or 'Obra sem objeto informado')[:160]}",
                "situacao": situacao,
                "objeto": objeto,
                "fornecedor_documento": _documento(r["doc"]),
                "esfera": limpar_texto(r["esfera"]),
                "data_base_painel": base,
                "painel": self.painel,
                "link": self.url(j.get("periodo")),
            }))
        return numerar_repetidas(sorted(itens, key=lambda x: x[0]))


class Transferegov:
    """Transferências federais ao município registradas no Transferegov, por plano de ação."""

    ibge = "3553807"
    municipio = "Taquarituba"
    id = "transferegov"
    nome = "Transferências federais por plano de ação (Transferegov)"
    descricao = ("Planos de ação de transferências especiais (emendas individuais repassadas direto à Prefeitura) e "
                 "de repasses fundo a fundo cadastrados no Transferegov, com situação, área, parlamentar e valores "
                 "previstos. O valor é o do plano, não o pagamento: o que foi pago está em Emendas parlamentares e "
                 "nas receitas do TCE. Convênios e contratos de repasse ainda não entram.")
    publicador = "Ministério da Gestão e da Inovação em Serviços Públicos · Transferegov.br"
    periodicidade = "Diária"
    base = "https://api.transferegov.gestao.gov.br"
    LIMITE = 1000

    def escopos_padrao(self, hoje, desde=None):
        return ["especiais", "fundo_a_fundo"]

    def consulta(self, caminho, **filtros):
        b = baixar_url(f"{self.base}/{caminho}", {**filtros, "limit": self.LIMITE}, timeout=90)
        dados = json.loads(b.decode("utf-8"))
        if not isinstance(dados, list):
            raise ValueError(f"Resposta inesperada do Transferegov em {caminho}")
        if len(dados) >= self.LIMITE:
            raise ValueError(f"Transferegov devolveu {len(dados)} linhas em {caminho}; a consulta precisa paginar")
        return dados

    def baixar(self, escopo):
        if escopo == "especiais":
            planos = self.consulta("transferenciasespeciais/plano_acao_especial", order="id_plano_acao",
                                   cnpj_beneficiario_plano_acao="eq." + CNPJ_MUNICIPIO[self.ibge])
            return json.dumps({"planos": planos}, ensure_ascii=False).encode("utf-8")
        if escopo == "fundo_a_fundo":
            planos = self.consulta("fundoafundo/plano_acao", order="id_plano_acao",
                                   codigo_ibge_municipio_ente_recebedor_plano_acao="eq." + self.ibge)
            ids = sorted({p["id_programa"] for p in planos if p.get("id_programa") is not None})
            programas = self.consulta("fundoafundo/programa", select="id_programa,nome_programa,ano_programa",
                                      id_programa="in.(" + ",".join(map(str, ids)) + ")") if ids else []
            return json.dumps({"planos": planos, "programas": programas}, ensure_ascii=False).encode("utf-8")
        raise ValueError(f"Escopo desconhecido: {escopo}")

    def limpar(self, escopo, bruto):
        j = json.loads(bruto.decode("utf-8"))
        itens = []
        if escopo == "especiais":
            for p in j["planos"]:
                if p["cnpj_beneficiario_plano_acao"] != CNPJ_MUNICIPIO[self.ibge]:
                    raise ValueError("Transferegov devolveu plano de outro beneficiário")
                codigo, ano = p["codigo_plano_acao"], int(p["ano_plano_acao"])
                custeio = float(p.get("valor_custeio_plano_acao") or 0)
                investimento = float(p.get("valor_investimento_plano_acao") or 0)
                parlamentar = limpar_texto(p.get("nome_parlamentar_emenda_plano_acao"))
                area = limpar_texto(p.get("codigo_descricao_areas_politicas_publicas_plano_acao"))
                situacao = limpar_texto(p.get("situacao_plano_acao"))
                itens.append((f"especial-{codigo}", {
                    "data": f"{ano}-01-01",
                    "ano": ano,
                    "valor": round(custeio + investimento, 2),
                    "orgao": limpar_texto(p.get("nome_beneficiario_plano_acao")),
                    "pessoa": parlamentar,
                    "titulo": f"Transferência especial {codigo} · {parlamentar or 'sem parlamentar'} · "
                              f"{(area or 'área não informada')[:120]} · {situacao}",
                    "modalidade": "Transferência especial",
                    "situacao": situacao,
                    "codigo_plano": codigo,
                    "area": area,
                    "valor_custeio": custeio,
                    "valor_investimento": investimento,
                    "emenda": limpar_texto(p.get("numero_emenda_parlamentar_plano_acao")),
                    "ano_emenda": limpar_texto(p.get("ano_emenda_parlamentar_plano_acao")),
                    "motivo_impedimento": limpar_texto(p.get("motivo_impedimento_plano_acao")),
                    "programacao": limpar_texto(p.get("descricao_programacao_orcamentaria_plano_acao")),
                    "link": f"{self.base}/transferenciasespeciais/plano_acao_especial?id_plano_acao=eq.{p['id_plano_acao']}",
                }))
        elif escopo == "fundo_a_fundo":
            programas = {p["id_programa"]: p for p in j.get("programas") or []}
            for p in j["planos"]:
                if str(p["codigo_ibge_municipio_ente_recebedor_plano_acao"]) != self.ibge:
                    raise ValueError("Transferegov devolveu plano de outro município")
                codigo = p["codigo_plano_acao"]
                inicio = p.get("data_inicio_vigencia_plano_acao")
                if not inicio:
                    raise ValueError(f"Plano fundo a fundo {codigo} sem início de vigência")
                programa = limpar_texto((programas.get(p.get("id_programa")) or {}).get("nome_programa"))
                orgao = limpar_texto(p.get("nome_orgao_repassador_plano_acao"))
                situacao = limpar_texto(p.get("situacao_plano_acao"))
                itens.append((f"fundo-{codigo}", {
                    "data": inicio[:10],
                    "ano": int(inicio[:4]),
                    "valor": p.get("valor_total_repasse_plano_acao"),
                    "orgao": orgao,
                    "pessoa": None,
                    "titulo": f"Fundo a fundo {codigo} · {programa or orgao or 'programa não informado'} · {situacao}",
                    "modalidade": "Fundo a fundo",
                    "situacao": situacao,
                    "codigo_plano": codigo,
                    "programa": programa,
                    "recebedor": limpar_texto(p.get("nome_fundo_recebedor_plano_acao"))
                                 or limpar_texto(p.get("nome_ente_recebedor_plano_acao")),
                    "vigencia_inicio": inicio[:10],
                    "vigencia_fim": (p.get("data_fim_vigencia_plano_acao") or "")[:10] or None,
                    "valor_total_plano": p.get("valor_total_plano_acao"),
                    "valor_repasse_emenda": p.get("valor_repasse_emenda_plano_acao"),
                    "valor_repasse_especifico": p.get("valor_repasse_especifico_plano_acao"),
                    "valor_repasse_voluntario": p.get("valor_repasse_voluntario_plano_acao"),
                    "valor_recursos_proprios": p.get("valor_recursos_proprios_plano_acao"),
                    "valor_custeio": p.get("valor_total_custeio_plano_acao"),
                    "valor_investimento": p.get("valor_total_investimento_plano_acao"),
                    "saldo_disponivel": p.get("valor_saldo_disponivel_plano_acao"),
                    "objetivos": (limpar_texto(p.get("objetivos_plano_acao")) or "")[:1500] or None,
                    "link": f"{self.base}/fundoafundo/plano_acao?id_plano_acao=eq.{p['id_plano_acao']}",
                }))
        else:
            raise ValueError(f"Escopo desconhecido: {escopo}")
        return numerar_repetidas(sorted(itens, key=lambda x: x[0]))


class TSEEleicoes:
    """Resultado oficial das eleições municipais no município: totais de comparecimento e votos por candidato."""

    ibge = "3553807"
    municipio = "Taquarituba"
    id = "tse_eleicoes"
    nome = "Eleições municipais · resultado oficial (TSE)"
    descricao = ("Totalização oficial do 1º turno para prefeito e vereador: eleitorado, comparecimento, abstenção, "
                 "brancos e nulos, e os votos de cada candidato com partido e situação (eleito, suplente, não eleito). "
                 "O número de votos fica em medida, não em valor.")
    publicador = "Tribunal Superior Eleitoral (TSE)"
    periodicidade = "A cada eleição (resultado definitivo não muda)"
    base = "https://resultados.tse.jus.br/oficial"
    ELEICOES = {"2024": ("ele2024", "619")}     # ano: (pasta, código da eleição municipal no TSE)
    CARGOS = {"prefeito": "0011", "vereador": "0013"}
    UF = "sp"

    def escopos_padrao(self, hoje, desde=None):
        return sorted(self.ELEICOES)

    def _json(self, url):
        return json.loads(baixar_url(url, timeout=90).decode("utf-8"))

    def baixar(self, escopo):
        pasta, ele = self.ELEICOES[escopo]
        raiz = f"{self.base}/{pasta}/{ele}"
        # O TSE usa código próprio de município. O cadastro da eleição traz o código IBGE ao lado.
        cadastro = self._json(f"{raiz}/config/mun-e{int(ele):06d}-cm.json")
        achados = [m for uf in cadastro.get("abr") or [] if uf.get("cd") == self.UF
                   for m in uf.get("mu") or [] if m.get("cdi") == self.ibge]
        if len(achados) != 1:
            raise ValueError(f"Município {self.ibge} ausente ou repetido no cadastro do TSE ({escopo})")
        cd = achados[0]["cd"]
        saida = {"codigo_tse": cd, "nome_tse": achados[0].get("nm"), "eleicao": ele, "cargos": {}}
        for cargo, cod in self.CARGOS.items():
            saida["cargos"][cargo] = self._json(f"{raiz}/dados/{self.UF}/{self.UF}{cd}-c{cod}-e{int(ele):06d}-u.json")
        return json.dumps(saida, ensure_ascii=False).encode("utf-8")

    @staticmethod
    def _n(v):
        return int(str(v).replace(".", ""))

    @staticmethod
    def _pct(v):
        return round(float(str(v).replace(",", ".")), 2)

    def limpar(self, escopo, bruto):
        j = json.loads(bruto.decode("utf-8"))
        cd, ele = j["codigo_tse"], j["eleicao"]
        link = f"{self.base}/app/index.html#/eleicao;e=e{ele};uf={self.UF};mu={cd}/resultados"
        itens = []
        for cargo in self.CARGOS:
            d = j["cargos"][cargo]
            if d.get("cdabr") != cd or d.get("ele") != ele:
                raise ValueError(f"Arquivo do TSE não corresponde ao município pedido ({cargo}, {escopo})")
            if d.get("tf") != "s":
                raise ValueError(f"Totalização do TSE ainda não é final ({cargo}, {escopo})")
            dia, mes, ano = d["dt"].split("/")
            data = f"{ano}-{mes}-{dia}"
            if ano != escopo:
                raise ValueError("Ano da eleição divergente no arquivo do TSE")
            e, v = d["e"], d["v"]
            nome_cargo = cargo.capitalize()
            comparecimento = self._n(e["c"])
            itens.append((f"{escopo}-{cargo}-totais", {
                "data": data, "ano": int(ano), "valor": None, "orgao": self.publicador, "pessoa": None,
                "titulo": f"Eleição {ano} · {nome_cargo} · {comparecimento} eleitores compareceram "
                          f"({str(self._pct(e['pcn'])).replace('.', ',')}% do eleitorado)",
                "cargo": nome_cargo, "tipo": "totais",
                "eleitorado": self._n(e["te"]), "comparecimento": comparecimento,
                "comparecimento_pct": self._pct(e["pcn"]),
                "abstencao": self._n(e["a"]), "abstencao_pct": self._pct(e["pan"]),
                "votos_validos": self._n(v["vv"]), "votos_brancos": self._n(v["vb"]),
                "votos_nulos": self._n(v["tvn"]), "votos_legenda": self._n(v["vl"]) if "vl" in v else None,
                "medida": comparecimento, "unidade": "eleitores",
                "codigo_tse": cd, "link": link,
            }))
            cargos = d.get("carg") or []
            if len(cargos) != 1:
                raise ValueError(f"Formato inesperado no arquivo do TSE ({cargo})")
            candidatos = [(par, c) for agr in cargos[0].get("agr") or [] for par in agr.get("par") or []
                          for c in par.get("cand") or []]
            if not candidatos:
                raise ValueError(f"Nenhum candidato no arquivo do TSE ({cargo}, {escopo})")
            for par, c in candidatos:
                votos = self._n(c["vap"])
                nome = limpar_texto(c.get("nm"))
                situacao = limpar_texto(c.get("st"))
                partido = limpar_texto(par.get("sg"))
                vices = [limpar_texto(x.get("nm")) for x in c.get("vs") or [] if x.get("tp") == "v"]
                itens.append((f"{escopo}-{cargo}-{c['sqcand']}", {
                    "data": data, "ano": int(ano), "valor": None, "orgao": self.publicador, "pessoa": nome,
                    "titulo": f"Eleição {ano} · {nome_cargo} · {nome} ({partido}) · {votos} votos · {situacao}",
                    "cargo": nome_cargo, "tipo": "candidato",
                    "nome_urna": limpar_texto(c.get("nmu")), "numero": limpar_texto(c.get("n")),
                    "partido": partido, "situacao": situacao, "eleito": c.get("e") == "s",
                    "validade_do_voto": limpar_texto(c.get("dvt")),
                    "medida": votos, "unidade": "votos", "votos_pct_validos": self._pct(c["pvapn"]),
                    "vice": vices[0] if vices else None,
                    "codigo_tse": cd, "link": link,
                }))
        return numerar_repetidas(sorted(itens, key=lambda x: x[0]))
