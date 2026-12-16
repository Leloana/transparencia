"""Indicadores de serviços públicos. Somente biblioteca padrão."""
import csv
import datetime as dt
import hashlib
import html
import io
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
import zipfile
from collections import defaultdict


def obter(url, params=None):
    dados = urllib.parse.urlencode(params, doseq=True, encoding="latin1").encode() if params else None
    req = urllib.request.Request(url, data=dados, headers={"Accept": "*/*", "User-Agent": "acervo-transparencia/1.0"})
    for i in range(3):
        try:
            with urllib.request.urlopen(req, timeout=120) as resposta:
                return resposta.read()
        except OSError as erro:
            if i == 2 or getattr(erro, "code", None) == 404:
                raise
            time.sleep(3 * (i + 1))


def item(fonte, data, codigo, nome, medida, unidade, link, **extra):
    return (f"{data}-{codigo}", {
        "data": data, "ano": int(data[:4]), "indicador": codigo, "conta": nome,
        "medida": medida, "unidade": unidade, "valor": None, "pessoa": None,
        "orgao": fonte.publicador, "titulo": f"{data[:7]} · {nome} · {medida} {unidade}",
        "link": link, **extra,
    })


class Escola:
    ibge = "3553807"
    id = "inep_escola"
    nome = "Matrículas e Ideb da rede municipal"
    descricao = "Creche, pré-escola e anos iniciais do fundamental, com Ideb municipal dos anos iniciais."
    periodicidade = "Censo anual e Ideb bienal"
    publicador = "Inep via IBGE Cidades"
    campos = {
        "13": {77883: ("creche", "Creche"), 5904: ("pre", "Pré-escola"),
               **{77941 + i*4: (f"ano{i+1}", f"{i+1}º ano") for i in range(5)},
               5913: ("medio", "Ensino médio"),
               77889: ("docentes_creche_mun", "Docentes municipais em creche"),
               5925: ("docentes_pre_mun", "Docentes municipais na pré-escola"),
               77997: ("docentes_fund1_mun", "Docentes municipais nos anos iniciais"),
               5934: ("docentes_medio", "Docentes no ensino médio"),
               77895: ("escolas_creche_mun", "Escolas municipais com creche"),
               5946: ("escolas_pre_mun", "Escolas municipais com pré-escola"),
               78053: ("escolas_fund1_mun", "Escolas municipais dos anos iniciais"),
               5955: ("escolas_medio", "Escolas de ensino médio")},
        "40": {78188: ("ideb", "Ideb municipal dos anos iniciais"),
               78192: ("ideb_finais", "Ideb público dos anos finais"),
               78197: ("ideb_medio", "Ideb público do ensino médio")},
    }

    def escopos_padrao(self, hoje, desde=None):
        return list(self.campos)

    def url(self, escopo):
        ids = "|".join(map(str, self.campos[escopo]))
        return f"https://servicodados.ibge.gov.br/api/v1/pesquisas/{escopo}/indicadores/{ids}/resultados/{self.ibge}"

    def baixar(self, escopo):
        return obter(self.url(escopo))

    def limpar(self, escopo, bruto):
        itens, vistos = [], set()
        for campo in json.loads(bruto):
            codigo, nome = self.campos[escopo][campo["id"]]
            local, = campo["res"]
            if local["localidade"] not in (self.ibge[:6], self.ibge) or codigo in vistos:
                raise ValueError("Série escolar inesperada")
            vistos.add(codigo)
            for ano, n in sorted(local["res"].items()):
                if int(ano) < 2022 or n in ("-", "...", "X", None):
                    continue
                ideb = escopo == "40"
                v = float(n) if ideb else int(n)
                if v < 0 or (ideb and not 0 <= v <= 10):
                    raise ValueError("Medida escolar fora da faixa")
                unidade = ("docentes" if codigo.startswith("docentes_") else
                           "escolas" if codigo.startswith("escolas_") else
                           "pontos" if ideb else "matrículas")
                itens.append(item(self, ano+"-01-01", codigo, nome, v,
                                  unidade, self.url(escopo)))
        if len(vistos) != len(self.campos[escopo]) or not itens:
            raise ValueError("Censo ou Ideb incompleto")
        return itens


class Servidores:
    id = "prefeitura_cargos"
    nome = "Servidores da Prefeitura por cargo"
    descricao = "Folha mensal da entidade 001. Contagem por ID e vínculos sem desligamento até o fim do mês."
    periodicidade = "Mensal"
    publicador = "Prefeitura de Taquarituba"

    def escopos_padrao(self, hoje, desde=None):
        ultimo = hoje.replace(day=1) - dt.timedelta(days=1)
        inicio = max(2023, desde or hoje.year-1)
        meses = {f"{a}-12" for a in range(inicio, hoje.year)}
        for _ in range(2):
            if ultimo.year >= inicio:
                meses.add(ultimo.strftime("%Y-%m"))
            ultimo = ultimo.replace(day=1) - dt.timedelta(days=1)
        return sorted(meses)

    def url(self, escopo):
        ano, mes = escopo.split("-")
        return ("https://taquaritubasp3.dcfiorilli.com.br:879/transparencia/versaoJson/Pessoal/"
                f"?ConectarExercicio={ano}&Listagem=Servidores&Empresa=1&Ano={ano}&MesFinalPeriodo={mes}")

    def baixar(self, escopo):
        return self.agregar(escopo, json.loads(obter(self.url(escopo))))

    @staticmethod
    def agregar(escopo, linhas):
        # Nenhum identificador pessoal sai da memória.
        pessoas, vinculos = defaultdict(set), defaultdict(set)
        for r in linhas:
            if r["EMPRESA"] != "001" or not r["ID"] or not r["REGISTRO"]:
                raise ValueError("Folha sem identificação válida")
            if r["DATADESLIGAMENTO"] and dt.date.fromisoformat(r["DATADESLIGAMENTO"]).isoformat()[:7] <= escopo:
                continue
            cargo = " ".join(r["CARGO"].upper().split())
            if not cargo or r["REGISTRO"] in vinculos[""]:
                raise ValueError("Cargo ausente ou vínculo duplicado")
            for chave in ("", cargo):
                pessoas[chave].add(r["ID"])
                vinculos[chave].add(r["REGISTRO"])
        if not pessoas:
            raise ValueError("Folha indisponível")
        return json.dumps([[c, len(pessoas[c]), len(vinculos[c])] for c in sorted(pessoas)]).encode()

    def limpar(self, escopo, bruto):
        return [item(self, escopo+"-01", cargo or "total", cargo or "Total da Prefeitura",
                     n, "servidores", self.url(escopo), vinculos=v, competencia=escopo)
                for cargo, n, v in json.loads(bruto)]


class Atendimentos:
    ibge = "3553807"
    id = "sus_atendimentos"
    nome = "Consultas e urgências do SUS"
    descricao = "Quatro procedimentos aprovados pelo SIA/SUS por local de atendimento e mês de processamento."
    periodicidade = "Mensal, com revisões"
    publicador = "Ministério da Saúde · DATASUS"
    url = "https://tabnet.datasus.gov.br/cgi/deftohtm.exe?sia/cnv/qasp.def"
    codigos = ("0301010064", "0301010072", "0301060061", "0301060096")
    meses = "Jan Fev Mar Abr Mai Jun Jul Ago Set Out Nov Dez".split()

    def escopos_padrao(self, hoje, desde=None):
        return [str(a) for a in range(max(2022, desde or hoje.year-1), hoje.year+1)]

    def baixar(self, escopo):
        form = obter(self.url).decode("latin1")

        def opcao(codigo):
            m = re.search(r'<OPTION VALUE="([0-9]+)">'+codigo+r'\s', form)
            if not m:
                raise ValueError(f"Opção ausente no TabNet: {codigo}")
            return m[1]
        arquivos = sorted(set(re.findall(r'VALUE="(qasp'+str(int(escopo))[-2:]+r'[01][0-9]\.dbf)"', form)))
        if not arquivos:
            raise ValueError("Ano ainda sem arquivos no TabNet")
        params = {"Linha": "Procedimento", "Coluna": "Ano/mês_processamento",
                  "Incremento": "Qtd.aprovada", "Arquivos": arquivos,
                  "SMunicípio": opcao(self.ibge[:6]), "SProcedimento": [opcao(c) for c in self.codigos],
                  "formato": "prn", "mostre": "Mostra"}
        bruto = obter(self.url.replace("deftohtm", "tabcgi"), params)
        # Recusar respostas truncadas antes de atualizar um ano já monitorado.
        esperado = {f"{escopo}/{self.meses[int(arq[6:8])-1]}" for arq in arquivos}
        recebidos = set(re.findall(r'"([0-9]{4}/[A-Za-z]{3})"', bruto.decode("latin1")))
        if recebidos != esperado:
            raise ValueError("Períodos do TabNet divergentes")
        return bruto

    def limpar(self, escopo, bruto):
        texto = html.unescape(re.sub("<[^>]*>", "", bruto.decode("latin1")))
        if not re.search(r"Município:\s*" + self.ibge[:6] + r"\s", texto) or "Qtd.aprovada" not in texto:
            raise ValueError("Resposta TabNet inválida")
        tabela = csv.reader((l for l in texto.splitlines() if l.startswith('"')), delimiter=";")
        cols = next(tabela)
        meses = [f"{escopo}/{m}" for m in self.meses]
        if cols[0] != "Procedimento" or cols[-1] != "Total" or cols[1:-1] != meses[:len(cols)-2]:
            raise ValueError("Meses incompletos no TabNet")
        itens, vistos = [], set()
        for linha in tabela:
            if linha[0] == "Total":
                continue
            codigo, nome = linha[0].split(" ", 1)
            if codigo not in self.codigos or codigo in vistos or len(linha) != len(cols):
                raise ValueError("Procedimento inválido")
            vistos.add(codigo)
            valores = [None if v == "-" else int(v) for v in linha[1:-1]]
            if sum(v for v in valores if v is not None) != int(linha[-1]):
                raise ValueError("Total divergente")
            for i, v in enumerate(valores, 1):
                if v is None:
                    continue
                itens.append(item(self, f"{escopo}-{i:02d}-01", codigo, nome, v,
                                  "procedimentos", self.url, competencia=f"{escopo}-{i:02d}"))
        if not itens:
            raise ValueError("TabNet sem produção")
        return itens


def linhas(b):
    """Lê apenas a primeira aba municipal do XLSX, sem extrair o ZIP no disco."""
    with zipfile.ZipFile(io.BytesIO(b)) as arquivo:
        nome, = [n for n in arquivo.namelist() if "Indicadores_Base Municipal" in n and n.endswith(".xlsx")]
        planilha = io.BytesIO(arquivo.read(nome))
    with zipfile.ZipFile(planilha) as x:
        textos = ["".join(n.itertext()) for n in ET.fromstring(x.read("xl/sharedStrings.xml"))]
        with x.open("xl/worksheets/sheet1.xml") as xml:
            for _, row in ET.iterparse(xml):
                if row.tag.endswith("}row"):
                    d = {}
                    for c in row.findall("{*}c"):
                        v = c.findtext("{*}v")
                        if v is not None:
                            col = c.attrib["r"].rstrip("0123456789")
                            d[col] = textos[int(v)] if c.get("t") == "s" else v
                    yield d
                    row.clear()


class Sinisa:
    ibge = "3553807"
    id = "sinisa_esgoto"
    nome = "Rede, tratamento e despesas do prestador de esgoto"
    descricao = "Indicadores municipais do SINISA. Despesas do prestador separadas do orçamento municipal."
    publicador = "Ministério das Cidades · SINISA"
    periodicidade = "Anual"
    base = "https://www.gov.br/cidades/pt-br/acesso-a-informacao/acoes-e-programas/saneamento/sinisa/resultados-sinisa"
    campos = {"IES0001": "Percentual", "IES2004": "Percentual",
              "IFE2002": "R$/m³", "IFE2005": "R$/economia/ano"}

    def escopos_padrao(self, hoje, desde=None):
        anos = ["2024"]
        for edicao in range(2026, hoje.year + 1):
            try:
                self.url(str(edicao-1))
            except urllib.error.HTTPError as e:
                if e.code == 404:
                    continue
            except (OSError, ValueError):
                # A coleta individual registra eventual falha sem bloquear as outras edições.
                pass
            anos.append(str(edicao-1))
        return anos

    def url(self, escopo):
        pagina = f"{self.base}/resultados-sinisa-{int(escopo)+1}"
        links = re.findall(r'href="([^"]+)"', obter(pagina).decode())
        url, = {l for l in links if l.startswith("https://www.gov.br/") and
                "esgoto" in l.lower() and l.lower().endswith(".zip")}
        return url

    def baixar(self, escopo):
        url = self.url(escopo)
        b = obter(url)
        rows = linhas(b)
        cabecalhos = [next(rows) for _ in range(10)]
        if "Ano de referência " + escopo not in cabecalhos[4].values():
            raise ValueError("Ano do SINISA divergente")
        municipio, = [r for r in rows if r.get("A") == self.ibge]
        return json.dumps({"url": url, "sha256_zip": hashlib.sha256(b).hexdigest(),
                           "titulos": cabecalhos[7], "unidades": cabecalhos[8],
                           "codigos": cabecalhos[9], "municipio": municipio}).encode()

    def limpar(self, escopo, bruto):
        d = json.loads(bruto)
        r = d["municipio"]
        itens = []
        for codigo, unidade in self.campos.items():
            col, = [k for k, v in d["codigos"].items() if v == codigo]
            if d["unidades"][col] != unidade or r["A"] != self.ibge:
                raise ValueError("Indicador SINISA inválido")
            itens.append(item(self, escopo+"-12-31", codigo, d["titulos"][col],
                              float(r[col]), unidade, d["url"], prestador=r["J"]))
        return itens


def baixar_consultas(cidades):
    form = obter(Atendimentos.url).decode("latin1")

    def opcao(codigo):
        return re.search(r'<OPTION VALUE="([0-9]+)">' + codigo + r'\s', form)[1]

    arquivos = sorted(set(re.findall(r'VALUE="(qasp[0-9]{4}\.dbf)"', form)))
    arquivos = [a for a in arquivos if 22 <= int(a[4:6]) <= dt.date.today().year % 100]
    if not arquivos:
        raise ValueError("Sem períodos do SIA/SUS")
    params = {"Linha": "Município", "Coluna": "Ano/mês_processamento", "Incremento": "Qtd.aprovada",
              "Arquivos": arquivos, "SMunicípio": [opcao(c[:6]) for c in cidades],
              "SProcedimento": opcao("0301010064"), "formato": "prn", "mostre": "Mostra"}
    return obter(Atendimentos.url.replace("deftohtm", "tabcgi"), params)


def limpar_consultas(cidades, bruto):
    texto = html.unescape(re.sub("<[^>]*>", "", bruto.decode("latin1")))
    if "Procedimento: 0301010064" not in texto or "Qtd.aprovada" not in texto:
        raise ValueError("Consulta regional inesperada")
    tabela = csv.reader((l for l in texto.splitlines() if l.startswith('"')), delimiter=";")
    cols = next(tabela)
    if cols[0] != "Município" or cols[-1] != "Total" or len(cols) < 3:
        raise ValueError("Cabeçalho regional inválido")
    meses = []
    for col in cols[1:-1]:
        ano, mes = col.split("/")
        meses.append(f"{int(ano)}-{Atendimentos.meses.index(mes)+1:02d}")
    if len(meses) != len(set(meses)):
        raise ValueError("Mês repetido no SIA/SUS")
    itens, vistos = [], set()
    for linha in tabela:
        if linha[0] == "Total":
            continue
        cod, = [c for c in cidades if linha[0].startswith(c[:6]+" ")]
        if cod in vistos or len(linha) != len(cols):
            raise ValueError("Série regional inválida")
        vistos.add(cod)
        if sum(int(v) for v in linha[1:-1] if v != "-") != int(linha[-1]):
            raise ValueError("Soma regional divergente")
        for mes, n in zip(meses, linha[1:-1]):
            if n == "-":
                continue  # Ausência de produção lançada não prova ausência de consultas.
            chave, d = item(Atendimentos, mes+"-01", "0301010064",
                            cidades[cod]+" · Consulta médica em atenção primária", int(n),
                            "procedimentos", Atendimentos.url, competencia=mes,
                            municipio_ibge=cod, municipio=cidades[cod], origem=Atendimentos.id)
            itens.append((cod+"-sus-"+chave, d))
    if vistos != set(cidades) or not itens:
        raise ValueError("Municípios ausentes no TabNet")
    return itens
