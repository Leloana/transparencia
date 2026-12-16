import json
import sqlite3
import unittest

from acervo.indicadores import indicadores
from acervo.servicos import Atendimentos, Servidores, Sinisa
from acervo.servidor import html_servicos


class TestServicos(unittest.TestCase):
    def test_folha_anonima(self):
        def linha(registro, cargo, saida=""):
            return dict(EMPRESA="001", ID="pessoa-123", REGISTRO=registro,
                        CARGO=cargo, DATADESLIGAMENTO=saida, NOME="Não publicar")
        linhas = [linha(1, "Docente"), linha(2, "DOCENTE"), linha(3, "Gestor"),
                  linha(4, "Médico", "2025-01-31")]
        bruto = Servidores.agregar("2025-01", linhas)
        self.assertEqual(json.loads(bruto), [["", 1, 3], ["DOCENTE", 1, 2], ["GESTOR", 1, 1]])
        self.assertEqual(bruto, Servidores.agregar("2025-01", reversed(linhas)))
        with self.assertRaises(ValueError):
            Servidores.agregar("2025-01", linhas * 2)

    def test_tabnet(self):
        texto = ('Município: 355380 TAQUARITUBA Qtd.aprovada\n'
                 '"Procedimento";"2025/Jan";"2025/Fev";"Total"\n'
                 '"0301010064 CONSULTA";-;4;4\n"Total";-;4;4')
        itens = Atendimentos().limpar("2025", texto.encode("latin1"))
        self.assertEqual([(k, v["medida"]) for k, v in itens], [("2025-02-01-0301010064", 4)])
        for ruim in ("355380", "2025/Jan", ";4;4"):
            with self.assertRaises(ValueError):
                Atendimentos().limpar("2025", texto.replace(ruim, "9").encode("latin1"))

    def test_sinisa(self):
        campos = Sinisa.campos
        d = dict(municipio={"A": "3553807", "J": "SABESP", **dict.fromkeys(campos, "87.73")},
                 url="exemplo", codigos={k: k for k in campos}, unidades=campos,
                 titulos=dict.fromkeys(campos, "Teste"))
        self.assertEqual(len(Sinisa().limpar("2024", json.dumps(d))), 4)
        d["municipio"]["A"] = "0"
        with self.assertRaises(ValueError):
            Sinisa().limpar("2024", json.dumps(d))

    def test_periodos(self):
        con = sqlite3.connect(":memory:")
        self.addCleanup(con.close)
        con.executescript("""
            CREATE TABLE registros(id INTEGER PRIMARY KEY, hash, fonte, chave, data, removido);
            CREATE TABLE versoes(hash, dados);
        """)
        def add(fonte, chave, medida, mes="2025-01"):
            d = dict(ano=int(mes[:4]), competencia=mes, indicador=chave, conta=chave, medida=medida)
            h = mes + chave
            con.execute("INSERT INTO versoes VALUES(?,?)", (h, json.dumps(d)))
            con.execute("INSERT INTO registros VALUES(NULL,?,?,?,?,0)", (h, fonte, chave, mes))
        add("tesouro_dca", "saude_301", 120)
        add("tesouro_dca", "educacao_365", 50)
        add("inep_escola", "creche", 3)
        add("inep_escola", "pre", 2, "2024-01")
        add("sus_atendimentos", "0301010064", 2)
        parcial = indicadores(con)["serie"][0]
        self.assertIsNone(parcial["atencao_basica_por_consulta_primaria"])
        self.assertIsNone(parcial["infantil_por_matricula"])
        for mes in range(2, 13):
            add("sus_atendimentos", "0301010064", 2, f"2025-{mes:02d}")
        add("inep_escola", "pre", 2)
        completo = indicadores(con)["serie"][0]
        self.assertEqual(completo["atencao_basica_por_consulta_primaria"], 5)
        self.assertEqual(completo["infantil_por_matricula"], 10)
        self.assertIn("Consultas", html_servicos(indicadores(con)))
        with self.assertRaises(ValueError):
            indicadores(con, "2025x")

    def test_regiao(self):
        from acervo.fontes import Regiao
        from acervo.regiao import comparacao
        from acervo.servidor import html_comparacao
        bruto = ('Procedimento: 0301010064 Qtd.aprovada\n'
                 '"Município";"2025/Jan";"2025/Fev";"Total"\n'
                 '"352180 ITAI";2;3;5\n"351540 FARTURA";1;2;3\n'
                 '"355300 TAGUAI";-;1;1\n"Total";3;6;9').encode("latin1")
        itens = Regiao().limpar("consultas", bruto)
        self.assertEqual(len(itens), 5)
        with self.assertRaises(ValueError):
            Regiao().limpar("consultas", bruto.replace(b"355300", b"355380"))
        con = sqlite3.connect(":memory:")
        self.addCleanup(con.close)
        con.executescript("""
            CREATE TABLE registros(id INTEGER PRIMARY KEY, hash, fonte, chave, escopo, data, removido);
            CREATE TABLE versoes(hash, dados);
        """)
        def incluir(chave, d, fonte):
            con.execute("INSERT INTO versoes VALUES(?,?)", (chave, json.dumps(d)))
            con.execute("INSERT INTO registros VALUES(NULL,?,?,?, ?,?,0)", (chave, fonte, chave, "2025", d["data"]))
        for chave, d in itens:
            incluir(chave, d, "regiao")
        for i, (_, d) in enumerate(itens[:2]):
            incluir(str(i), {**d, "medida": 10, "municipio_ibge": "3553807"}, "sus_atendimentos")
        incluir("9999999-sus-2018", {**d, "data": "2018-01-01", "municipio_ibge": "9999999"}, "regiao")
        dados = comparacao(con, "2025")
        self.assertEqual(dados["anos"], ["2025"])
        self.assertEqual([c["nome"] for c in dados["municipios"]],
                         ["Taquarituba", "Itaí", "Fartura", "Taguaí"])
        self.assertEqual([c["indicadores"]["consultas"] for c in dados["municipios"]], [20, 5, 3, None])
        self.assertIn("1 de 2 meses", html_comparacao(dados))
