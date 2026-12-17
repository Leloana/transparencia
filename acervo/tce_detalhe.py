"""Despesas do TCE-SP com a classificação completa, a partir do arquivo anual em massa.

A API mensal (`tce_despesas`) traz só empenho, evento, fornecedor, data e valor. O arquivo anual
`despesas-AAAA.zip` (todos os municípios paulistas, cerca de 2 GB compactado e 15 GB aberto) traz também
função, subfunção, programa, ação, elemento, fonte de recurso, modalidade de licitação e o histórico
do empenho, além de um identificador por linha (`id_despesa_detalhe`).

O arquivo é lido enquanto chega: a resposta HTTP passa direto pelo descompactador, só as linhas de
Taquarituba ficam na memória e nada de 2 GB é gravado em disco. No fim, o CRC-32 e o tamanho do CSV
descompactado são conferidos com o diretório central do zip: download truncado ou corrompido vira
erro, nunca uma coleta pela metade.
"""
import csv
import datetime as dt
import io
import re
import struct
import urllib.request
import zlib

from .novas_fontes import formatar_cnpj, limpar_texto, mascarar_cpf, sem_acento, sem_repetidas

IBGE_TAQUARITUBA = "3553807"
URL_ZIP = "https://transparencia.tce.sp.gov.br/sites/default/files/conjunto-dados/despesas-{ano}.zip"
USER_AGENT = "acervo-transparencia/1.0 (coleta de dados abertos)"
BLOCO = 1 << 20

COLUNAS = ["id_despesa_detalhe", "ano_exercicio", "ds_municipio", "codigo_municipio_ibge", "ds_orgao",
           "mes_referencia", "mes_ref_extenso", "tp_despesa", "nr_empenho", "tp_identificador_despesa",
           "nr_identificador_despesa", "ds_despesa", "dt_emissao_despesa", "vl_despesa", "ds_funcao_governo",
           "ds_subfuncao_governo", "cd_programa", "ds_programa", "cd_acao", "ds_acao", "ds_fonte_recurso",
           "ds_cd_aplicacao_fixo", "ds_modalidade_lic", "ds_elemento", "historico_despesa"]

# Classificação funcional (Portaria MOG 42/1999 e atualizações). O arquivo do TCE traz só o nome;
# o código sai desta tabela. Nome que não estiver aqui fica sem código (nunca é adivinhado).
FUNCOES = {
    "01": "Legislativa", "02": "Judiciária", "03": "Essencial à Justiça", "04": "Administração",
    "05": "Defesa Nacional", "06": "Segurança Pública", "07": "Relações Exteriores", "08": "Assistência Social",
    "09": "Previdência Social", "10": "Saúde", "11": "Trabalho", "12": "Educação", "13": "Cultura",
    "14": "Direitos da Cidadania", "15": "Urbanismo", "16": "Habitação", "17": "Saneamento",
    "18": "Gestão Ambiental", "19": "Ciência e Tecnologia", "20": "Agricultura", "21": "Organização Agrária",
    "22": "Indústria", "23": "Comércio e Serviços", "24": "Comunicações", "25": "Energia", "26": "Transporte",
    "27": "Desporto e Lazer", "28": "Encargos Especiais", "99": "Reserva de Contingência",
}
SUBFUNCOES = {
    "031": "Ação Legislativa", "032": "Controle Externo", "061": "Ação Judiciária",
    "062": "Defesa do Interesse Público no Processo Judiciário", "091": "Defesa da Ordem Jurídica",
    "092": "Representação Judicial e Extrajudicial", "121": "Planejamento e Orçamento",
    "122": "Administração Geral", "123": "Administração Financeira", "124": "Controle Interno",
    "125": "Normatização e Fiscalização", "126": "Tecnologia da Informação", "127": "Ordenamento Territorial",
    "128": "Formação de Recursos Humanos", "129": "Administração de Receitas", "130": "Administração de Concessões",
    "131": "Comunicação Social", "181": "Policiamento", "182": "Defesa Civil", "183": "Informação e Inteligência",
    "241": "Assistência ao Idoso", "242": "Assistência ao Portador de Deficiência",
    "243": "Assistência à Criança e ao Adolescente", "244": "Assistência Comunitária",
    "271": "Previdência Básica", "272": "Previdência do Regime Estatutário", "273": "Previdência Complementar",
    "274": "Previdência Especial", "301": "Atenção Básica", "302": "Assistência Hospitalar e Ambulatorial",
    "303": "Suporte Profilático e Terapêutico", "304": "Vigilância Sanitária", "305": "Vigilância Epidemiológica",
    "306": "Alimentação e Nutrição", "331": "Proteção e Benefícios ao Trabalhador", "332": "Relações de Trabalho",
    "333": "Empregabilidade", "334": "Fomento ao Trabalho", "361": "Ensino Fundamental", "362": "Ensino Médio",
    "363": "Ensino Profissional", "364": "Ensino Superior", "365": "Educação Infantil",
    "366": "Educação de Jovens e Adultos", "367": "Educação Especial", "368": "Educação Básica",
    "391": "Patrimônio Histórico, Artístico e Arqueológico", "392": "Difusão Cultural",
    "421": "Custódia e Reintegração Social", "422": "Direitos Individuais, Coletivos e Difusos",
    "423": "Assistência aos Povos Indígenas", "451": "Infra-Estrutura Urbana", "452": "Serviços Urbanos",
    "453": "Transportes Coletivos Urbanos", "481": "Habitação Rural", "482": "Habitação Urbana",
    "511": "Saneamento Básico Rural", "512": "Saneamento Básico Urbano",
    "541": "Preservação e Conservação Ambiental", "542": "Controle Ambiental",
    "543": "Recuperação de Áreas Degradadas", "544": "Recursos Hídricos", "545": "Meteorologia",
    "571": "Desenvolvimento Científico", "572": "Desenvolvimento Tecnológico e Engenharia",
    "573": "Difusão do Conhecimento Científico e Tecnológico", "601": "Promoção da Produção Vegetal",
    "602": "Promoção da Produção Animal", "603": "Defesa Sanitária Vegetal", "604": "Defesa Sanitária Animal",
    "605": "Abastecimento", "606": "Extensão Rural", "607": "Irrigação", "608": "Promoção da Produção Agropecuária",
    "609": "Defesa Agropecuária", "631": "Reforma Agrária", "632": "Colonização", "661": "Promoção Industrial",
    "662": "Produção Industrial", "663": "Mineração", "664": "Propriedade Industrial",
    "665": "Normalização e Qualidade", "691": "Promoção Comercial", "692": "Comercialização",
    "693": "Comércio Exterior", "694": "Serviços Financeiros", "695": "Turismo", "721": "Comunicações Postais",
    "722": "Telecomunicações", "751": "Conservação de Energia", "752": "Energia Elétrica",
    "753": "Combustíveis Minerais", "754": "Biocombustíveis", "781": "Transporte Aéreo",
    "782": "Transporte Rodoviário", "783": "Transporte Ferroviário", "784": "Transporte Hidroviário",
    "785": "Transportes Especiais", "811": "Desporto de Rendimento", "812": "Desporto Comunitário", "813": "Lazer",
    "841": "Refinanciamento da Dívida Interna", "842": "Refinanciamento da Dívida Externa",
    "843": "Serviço da Dívida Interna", "844": "Serviço da Dívida Externa", "845": "Outras Transferências",
    "846": "Outros Encargos Especiais", "847": "Transferências para a Educação Básica",
    "999": "Reserva de Contingência",
}


def normalizar_nome(s):
    """Nome para comparação: sem acento, maiúsculo, só letras e números, com 'infraestrutura' unificado."""
    s = re.sub(r"[^A-Z0-9]+", " ", sem_acento(s or "").upper()).strip()
    return s.replace("INFRA ESTRUTURA", "INFRAESTRUTURA")


# Grafias erradas que o próprio arquivo do TCE usa (conferidas no arquivo de 2025).
ERROS_DE_GRAFIA = {"SERVICOS URBNOS": "Serviços Urbanos",
                   "ASSISTENCIA A CRIANCA E AO ADOSLESCENTE": "Assistência à Criança e ao Adolescente",
                   # nomes novos da Portaria (a DCA já usa; o TCE pode passar a usar)
                   "ASSISTENCIA A PESSOA IDOSA": "Assistência ao Idoso",
                   "ASSISTENCIA A PESSOA COM DEFICIENCIA": "Assistência ao Portador de Deficiência"}

_CODIGO_FUNCAO = {normalizar_nome(v): k for k, v in FUNCOES.items()}
_CODIGO_SUBFUNCAO = {normalizar_nome(v): k for k, v in SUBFUNCOES.items()}
_CODIGO_SUBFUNCAO.update({errado: _CODIGO_SUBFUNCAO[normalizar_nome(certo)] for errado, certo in ERROS_DE_GRAFIA.items()})


def codigo_funcao(nome):
    return _CODIGO_FUNCAO.get(normalizar_nome(nome))


def codigo_subfuncao(nome):
    return _CODIGO_SUBFUNCAO.get(normalizar_nome(nome))


# ---------------------------------------------------------------- licitação citada no histórico

# Formato do sistema contábil usado pela Prefeitura, por exemplo:
# "Licitacao de Registro de Precos: 000024/24 - Ano Mod.: 2024 - Modalidade: PREGAO ELETRONICO - No Mod.: 15"
_LICITACAO = re.compile(
    r"Licita[cç][aã]o(?P<tipo>[^:;]{0,40}):\s*(?P<processo>\d{1,8})\s*/\s*(?P<ano_processo>\d{2,4})\s*-\s*"
    r"Ano\s+Mod\.?\s*:\s*(?P<ano>\d{4})\s*-\s*Modalidade\s*:\s*(?P<modalidade>[^-;]+?)\s*-\s*"
    r"N[oº°]?\.?\s*Mod\.?\s*:\s*(?P<numero>\d{1,8})", re.IGNORECASE)


def ano_quatro(a):
    a = int(a)
    return a + 2000 if a < 100 else a


# "PROCESSO ADM LICITATORIO No 12/2025": só o número do processo administrativo.
_PROCESSO_ADM = re.compile(r"PROCESSO\s+ADM(?:INISTRATIVO)?\.?\s+LICITAT[OÓ]RIO\s+N[oº°]?\.?\s*(\d{1,8})\s*/\s*(\d{4}|\d{2})\b",
                           re.IGNORECASE)


def licitacao_no_historico(texto):
    """Licitação citada no histórico do empenho, ou None. Só o padrão completo conta: 'Ano Mod.' sozinho
    aparece em descrição de veículo e não é licitação. Sem o padrão completo, aceita 'PROCESSO ADM
    LICITATORIO No N/AAAA' (só o processo, sem modalidade nem número da modalidade)."""
    m = _LICITACAO.search(texto or "")
    if not m:
        p = _PROCESSO_ADM.search(texto or "")
        if not p:
            return None
        return {"tipo": "processo administrativo", "processo": int(p[1]), "ano_processo": ano_quatro(p[2]),
                "ano": None, "modalidade": None, "numero": None, "trecho": p.group(0)}
    return {
        "tipo": limpar_texto(m["tipo"]) or None,
        "processo": int(m["processo"]), "ano_processo": ano_quatro(m["ano_processo"]),
        "ano": int(m["ano"]), "modalidade": normalizar_nome(m["modalidade"]), "numero": int(m["numero"]),
        "trecho": m.group(0),
    }


# ---------------------------------------------------------------- leitura do zip enquanto baixa

def _ler(fluxo, n):
    partes, falta = [], n
    while falta:
        b = fluxo.read(falta)
        if not b:
            raise ValueError("arquivo do TCE terminou antes do esperado (download truncado)")
        partes.append(b)
        falta -= len(b)
    return b"".join(partes)


def _diretorio_central(resto):
    """CRC-32 e tamanho descompactado do único arquivo do zip, lidos do diretório central."""
    i = resto.find(b"PK\x01\x02")
    if i < 0:
        raise ValueError("zip do TCE sem diretório central (download truncado)")
    (_, _, _, _, _, _, _, crc, _, tam, nl, el, cl) = struct.unpack("<IHHHHHHIIIHHH", resto[i:i + 34])
    extra = resto[i + 46 + nl:i + 46 + nl + el]
    if tam == 0xFFFFFFFF:                       # ZIP64: o tamanho real fica no campo extra 0x0001
        j = 0
        while j + 4 <= len(extra):
            tag, tam_campo = struct.unpack("<HH", extra[j:j + 4])
            if tag == 1:
                tam = struct.unpack("<Q", extra[j + 4:j + 12])[0]
                break
            j += 4 + tam_campo
        else:
            raise ValueError("zip do TCE sem o tamanho ZIP64")
    if resto.find(b"PK\x01\x02", i + 4) >= 0:
        raise ValueError("zip do TCE com mais de um arquivo; formato mudou")
    if resto.find(b"PK\x05\x06", i) < 0:
        raise ValueError("zip do TCE sem o fim do diretório central (download truncado)")
    return crc, tam


def filtrar_zip(fluxo, ibge=IBGE_TAQUARITUBA):
    """Lê o zip (um CSV só, compactado com deflate) do fluxo e devolve (cabeçalho, linhas do município, total
    de linhas lidas). Confere CRC-32 e tamanho com o diretório central."""
    cab = _ler(fluxo, 30)
    sig, _, flag, metodo, _, _, _, _, _, nl, el = struct.unpack("<IHHHHHIIIHH", cab)
    if sig != 0x04034B50 or metodo != 8:
        raise ValueError("arquivo do TCE não é um zip com deflate; formato mudou")
    nome = _ler(fluxo, nl).decode("latin-1")
    _ler(fluxo, el)
    if not nome.lower().endswith(".csv"):
        raise ValueError(f"zip do TCE traz {nome!r} em vez de um CSV")
    z = zlib.decompressobj(-15)
    crc, tamanho, total = 0, 0, 0
    marca = f";{ibge};".encode()
    sobra, cabecalho, linhas = b"", None, []
    while not z.eof:
        bloco = fluxo.read(BLOCO)
        if not bloco:
            raise ValueError("arquivo do TCE terminou antes do esperado (download truncado)")
        saida = z.decompress(bloco)
        if not saida:
            continue
        crc = zlib.crc32(saida, crc)
        tamanho += len(saida)
        buf = sobra + saida
        corte = buf.rfind(b"\n")
        if corte < 0:
            sobra = buf
            continue
        completo, sobra = buf[:corte + 1], buf[corte + 1:]
        if cabecalho is None:
            fim = completo.find(b"\n")
            cabecalho = completo[:fim].rstrip(b"\r")
            completo = completo[fim + 1:]
        total += completo.count(b"\n")
        inicio = 0
        while (k := completo.find(marca, inicio)) >= 0:
            a = completo.rfind(b"\n", 0, k) + 1
            b = completo.find(b"\n", k)
            linha = completo[a:b].rstrip(b"\r")
            if linha.split(b";", 4)[3] == ibge.encode():      # o código precisa estar na coluna certa
                linhas.append(linha)
            inicio = b + 1
    if sobra.strip():
        total += 1
        if marca in sobra and sobra.split(b";", 4)[3] == ibge.encode():
            linhas.append(sobra.rstrip(b"\r"))
    resto = z.unused_data + fluxo.read()
    crc_zip, tam_zip = _diretorio_central(resto)
    if crc != crc_zip or tamanho != tam_zip:
        raise ValueError(f"CSV do TCE não confere com o zip (CRC {crc:08x} x {crc_zip:08x}, "
                         f"{tamanho} x {tam_zip} bytes); download corrompido")
    return cabecalho, linhas, total


# ---------------------------------------------------------------- fonte

def _valor(s):
    s = (s or "").strip()
    if not s:
        return None
    return float(s.replace(".", "").replace(",", ".")) if "," in s else float(s)


def _data(s):
    try:
        return dt.datetime.strptime((s or "").strip(), "%d/%m/%Y").date().isoformat()
    except ValueError:
        return None


def _codigo_e_nome(s):
    """'31901151 - OUTROS ADICIONAIS' -> ('31901151', 'OUTROS ADICIONAIS')."""
    s = limpar_texto(s) or ""
    m = re.match(r"^(\d[\d.]*)\s*-\s*(.*)$", s)
    return (m[1], limpar_texto(m[2])) if m else (None, s or None)


class TCEDespesasDetalhe:
    id = "tce_despesas_detalhe"
    nome = "Despesas com classificação completa (arquivo anual do TCE-SP)"
    descricao = ("Os mesmos eventos de despesa da API mensal (empenho, reforço, anulação, liquidação e pagamento), "
                 "lidos do arquivo anual em massa do TCE-SP, com função, subfunção, programa, ação, elemento, "
                 "fonte de recurso, modalidade de licitação, histórico do empenho e a licitação citada nele.")
    publicador = "Tribunal de Contas do Estado de São Paulo (TCE-SP)"
    periodicidade = "anual, regravado pelo TCE quase todo dia; coletado uma vez por semana"
    ibge = IBGE_TAQUARITUBA

    def escopos_padrao(self, hoje, desde=None):
        """O TCE publica o arquivo de um ano depois que ele acaba e segue regravando com correções (em dezembro
        de 2026, despesas-2025.zip era atualizado todo dia e despesas-2026.zip não existia). A rotina pega o
        último ano fechado e o ano corrente só se o arquivo já existir.

        Cada ano ocupa uns 175 MB na memória até a gravação (o coletor guarda todos os períodos antes de abrir a
        transação). Por isso a carga automática (--desde, --novas) traz só os dois últimos anos fechados; os
        anteriores vêm um por vez: ./coletar.sh --fontes tce_despesas_detalhe --escopos 2021"""
        primeiro = max(desde, hoje.year - 2, 2014) if desde else hoje.year - 1
        anos = [str(a) for a in range(primeiro, hoje.year)]
        if self.publicado(hoje.year):
            anos.append(str(hoje.year))
        return anos

    def publicado(self, ano):
        pedido = urllib.request.Request(self.url(ano), method="HEAD", headers={"User-Agent": USER_AGENT})
        try:
            with urllib.request.urlopen(pedido, timeout=30) as r:
                return r.status == 200
        except Exception:      # noqa: BLE001 (404 ou rede fora: o ano não entra nesta rodada)
            return False

    def url(self, escopo):
        return URL_ZIP.format(ano=int(escopo))

    def baixar(self, escopo):
        """Devolve só as linhas do município (CSV em latin-1, com cabeçalho). É isso que fica como bruto."""
        pedido = urllib.request.Request(self.url(escopo), headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(pedido, timeout=120) as resposta:
            cabecalho, linhas, _ = filtrar_zip(resposta, self.ibge)
        if cabecalho is None:
            raise ValueError("arquivo do TCE vazio")
        return b"\r\n".join([cabecalho, *linhas]) + b"\r\n"

    def limpar(self, escopo, bruto):
        texto = bruto.decode("latin-1")
        leitor = csv.reader(io.StringIO(texto), delimiter=";")
        cab = next(leitor, None)
        if cab != COLUNAS:
            raise ValueError(f"colunas do arquivo do TCE mudaram: {cab}")
        itens = []
        for n, r in enumerate(leitor, 2):
            if not r:
                continue
            if len(r) != len(COLUNAS):
                raise ValueError(f"linha {n} do arquivo do TCE com {len(r)} colunas em vez de {len(COLUNAS)}")
            x = dict(zip(COLUNAS, r))
            if x["codigo_municipio_ibge"] != self.ibge or x["ano_exercicio"] != escopo:
                raise ValueError(f"linha {n} de outro município ou ano")
            ident = limpar_texto(x["tp_identificador_despesa"]) or ""
            doc_bruto = re.sub(r"\D", "", x["nr_identificador_despesa"] or "")
            if ident.upper().startswith("CNPJ"):
                tipo_pessoa, doc = "PJ", formatar_cnpj(doc_bruto)
            elif ident.upper().startswith("CPF"):
                tipo_pessoa, doc = "PF", mascarar_cpf(doc_bruto)
            elif "FISICA" in sem_acento(ident).upper():
                tipo_pessoa, doc = "PF", (f"código TCE {doc_bruto}" if doc_bruto else None)
            else:
                tipo_pessoa, doc = None, (limpar_texto(x["nr_identificador_despesa"]) or None)
            elemento_cod, elemento = _codigo_e_nome(x["ds_elemento"])
            aplicacao_cod, aplicacao = _codigo_e_nome(x["ds_cd_aplicacao_fixo"])
            funcao, subfuncao = limpar_texto(x["ds_funcao_governo"]), limpar_texto(x["ds_subfuncao_governo"])
            cf, cs = codigo_funcao(funcao), codigo_subfuncao(subfuncao)
            evento = limpar_texto(x["tp_despesa"])
            empenho = limpar_texto(x["nr_empenho"])
            fornecedor = limpar_texto(x["ds_despesa"])
            historico = limpar_texto(x["historico_despesa"])
            valor = _valor(x["vl_despesa"])
            d = {
                "data": _data(x["dt_emissao_despesa"]), "valor": valor,
                "orgao": limpar_texto(x["ds_orgao"]), "pessoa": fornecedor,
                "titulo": f"{evento} · empenho {empenho} · {fornecedor or 'sem fornecedor'}",
                "id_tce": x["id_despesa_detalhe"].strip(), "ano": int(escopo),
                "mes": int(x["mes_referencia"]) if x["mes_referencia"].strip().isdigit() else None,
                "evento": evento, "empenho": empenho,
                "fornecedor_tipo": tipo_pessoa, "fornecedor_documento": doc,
                "funcao": funcao, "funcao_codigo": cf, "subfuncao": subfuncao,
                "subfuncao_codigo": f"{cf}.{cs}" if cf and cs else None,
                "programa_codigo": limpar_texto(x["cd_programa"]), "programa": limpar_texto(x["ds_programa"]),
                "acao_codigo": limpar_texto(x["cd_acao"]), "acao": limpar_texto(x["ds_acao"]),
                "fonte_recurso": limpar_texto(x["ds_fonte_recurso"]),
                "codigo_aplicacao": aplicacao_cod, "aplicacao": aplicacao,
                "modalidade_licitacao": limpar_texto(x["ds_modalidade_lic"]),
                "elemento_codigo": elemento_cod, "elemento": elemento,
                "historico": historico, "licitacao": licitacao_no_historico(historico),
                "link": "https://transparencia.tce.sp.gov.br/municipio/taquarituba",
                "origem": self.url(escopo),
            }
            itens.append((d["id_tce"], d))
        if not itens:
            raise ValueError(f"nenhuma linha de Taquarituba no arquivo do TCE de {escopo}")
        return sem_repetidas(sorted(itens, key=lambda x: x[0]), "linha do TCE")
