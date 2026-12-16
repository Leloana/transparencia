"""Testes das fontes de obras (TCE-SP), Transferegov e PNCP por CNPJ, sem rede."""
import datetime as dt
import json
import sqlite3
import unittest
from unittest import mock

from acervo import banco, coletar, fontes
from acervo.fontes import FONTES, PNCPContratos, Regiao
from acervo.fontes_extra import CNPJ_MUNICIPIO, TCEObras, Transferegov

COLUNAS = TCEObras.COLUNAS


def _obras(linhas, colunas=COLUNAS, base="Data Base: 17/10/2026"):
    return json.dumps({"periodo": 1, "data_base": base,
                       "tabela": {"metadata": [{"colName": c} for c in colunas], "resultset": linhas}}).encode()


LINHA = ["Taquarituba", "Paralisada", "MUNICIPAL", 1000.5, "EMPRESA X LTDA", "42438587000165",
         "PREFEITURA MUNICIPAL DE TAQUARITUBA", 2019, "CONSTRUÇÃO DE CRECHE"]


class TestObras(unittest.TestCase):
    def test_limpa_e_chave_nao_depende_da_situacao(self):
        f = TCEObras()
        (chave, d), = f.limpar("atual", _obras([LINHA]))
        self.assertEqual((d["data"], d["valor"], d["situacao"], d["pessoa"]), ("2019-01-01", 1000.5, "Paralisada", "EMPRESA X LTDA"))
        self.assertEqual(d["fornecedor_documento"], "42.438.587/0001-65")
        self.assertEqual(d["data_base_painel"], "2026-10-17")
        outra = list(LINHA)
        outra[1] = "Em execução - atrasada"
        self.assertEqual(f.limpar("atual", _obras([outra]))[0][0], chave)

    def test_linhas_iguais_nao_colidem(self):
        itens = TCEObras().limpar("atual", _obras([LINHA, LINHA]))
        self.assertEqual(len({c for c, _ in itens}), 2)

    def test_municipio_sem_obras_e_lista_vazia(self):
        self.assertEqual(TCEObras().limpar("atual", _obras([])), [])

    def test_formato_mudou_vira_erro(self):
        with self.assertRaises(ValueError):
            TCEObras().limpar("atual", _obras([LINHA[:-1]], COLUNAS[:-1]))
        ruim = list(LINHA)
        ruim[1] = "Concluída"
        with self.assertRaises(ValueError):
            TCEObras().limpar("atual", _obras([ruim]))
        with self.assertRaises(ValueError):
            TCEObras().limpar("atual", _obras([LINHA], base="sem data"))


class TestTransferegov(unittest.TestCase):
    ESPECIAL = {"id_plano_acao": 7, "codigo_plano_acao": "0903-000007", "ano_plano_acao": 2024,
                "situacao_plano_acao": "CIENTE", "cnpj_beneficiario_plano_acao": "46634218000107",
                "nome_beneficiario_plano_acao": "MUNICIPIO DE TAQUARITUBA",
                "nome_parlamentar_emenda_plano_acao": "Fulano", "valor_custeio_plano_acao": 100.0,
                "valor_investimento_plano_acao": 50.25, "numero_conta_plano_acao": 123,
                "codigo_descricao_areas_politicas_publicas_plano_acao": "10-Saúde"}
    FUNDO = {"id_plano_acao": 9, "codigo_plano_acao": "308-9", "situacao_plano_acao": "AUTORIZADO",
             "codigo_ibge_municipio_ente_recebedor_plano_acao": "3553807", "id_programa": 8,
             "data_inicio_vigencia_plano_acao": "2023-06-27", "valor_total_repasse_plano_acao": 221153.62,
             "nome_orgao_repassador_plano_acao": "Ministério da Cultura"}

    def test_especial(self):
        (chave, d), = Transferegov().limpar("especiais", json.dumps({"planos": [self.ESPECIAL]}).encode())
        self.assertEqual(chave, "especial-0903-000007")
        self.assertEqual((d["data"], d["valor"], d["pessoa"], d["situacao"]), ("2024-01-01", 150.25, "Fulano", "CIENTE"))
        self.assertFalse(any("conta" in k or "agencia" in k or "banco" in k for k in d))

    def test_fundo_a_fundo(self):
        bruto = json.dumps({"planos": [self.FUNDO], "programas": [{"id_programa": 8, "nome_programa": "Lei Paulo Gustavo"}]}).encode()
        (chave, d), = Transferegov().limpar("fundo_a_fundo", bruto)
        self.assertEqual((chave, d["data"], d["valor"], d["programa"]), ("fundo-308-9", "2023-06-27", 221153.62, "Lei Paulo Gustavo"))

    def test_recusa_plano_de_outro_municipio(self):
        outro = {**self.ESPECIAL, "cnpj_beneficiario_plano_acao": "00000000000191"}
        with self.assertRaises(ValueError):
            Transferegov().limpar("especiais", json.dumps({"planos": [outro]}).encode())
        with self.assertRaises(ValueError):
            Transferegov().limpar("fundo_a_fundo", json.dumps({"planos": [{**self.FUNDO, "codigo_ibge_municipio_ente_recebedor_plano_acao": "3521804"}]}).encode())

    def test_consulta_cheia_vira_erro(self):
        f = Transferegov()
        with mock.patch("acervo.fontes_extra.baixar_url", return_value=json.dumps([{}] * f.LIMITE).encode()):
            with self.assertRaises(ValueError):
                f.consulta("x")


class TestRegional(unittest.TestCase):
    def test_cnpj_segue_o_municipio(self):
        f = PNCPContratos()
        self.assertEqual(f.cnpj, fontes.CNPJ_PREFEITURA)
        reg = Regiao()
        origem, periodo = reg.origem("3521804-pncp_contratos-2026")
        self.assertEqual((origem.cnpj, periodo), (CNPJ_MUNICIPIO["3521804"], "2026"))
        self.assertEqual(set(CNPJ_MUNICIPIO), {"3553807", *fontes.VIZINHOS})

    def test_obra_antiga_de_vizinho_fica_e_valor_nao_entra_em_soma(self):
        itens = Regiao().limpar("3515400-obras-atual", _obras([LINHA]))
        (chave, d), = itens
        self.assertTrue(chave.startswith("3515400-obras-atual-2019-"))
        self.assertIsNone(d["valor"])
        self.assertEqual((d["valor_origem"], d["municipio"], d["origem"]), (1000.5, "Fartura", "tce_obras"))

    def test_fontes_registradas(self):
        self.assertIn("tce_obras", FONTES)
        self.assertIn("transferegov", FONTES)


class TestTiposNovos(unittest.TestCase):
    def test_so_os_tipos_nunca_coletados(self):
        con = sqlite3.connect(":memory:")
        con.row_factory = sqlite3.Row
        con.executescript(banco.ESQUEMA)
        self.addCleanup(con.close)

        class Composta:
            id = "regiao"
            tipos = {"pop": None, "obras": None}

            def escopos_padrao(self, hoje, desde=None):
                return ["3521804-pop-censo", "3521804-obras-atual", "consultas"]

        hoje = dt.date(2026, 12, 16)
        self.assertEqual(coletar.escopos_de_tipos_novos(con, FONTES["tce_obras"], hoje, None), [])
        con.execute("INSERT INTO execucoes(fonte, escopos, inicio, fim, status, hash_eventos, hash_anterior, hash) "
                    "VALUES ('regiao', ?, 'x', 'x', 'ok', '', '', '')", (json.dumps(["3521804-pop-censo", "consultas"]),))
        self.assertEqual(coletar.escopos_de_tipos_novos(con, Composta(), hoje, None), ["3521804-obras-atual"])
        con.execute("INSERT INTO execucoes(fonte, escopos, inicio, fim, status, hash_eventos, hash_anterior, hash) "
                    "VALUES ('regiao', ?, 'x', 'x', 'ok', '', '', '')", (json.dumps(["3521804-obras-atual"]),))
        self.assertEqual(coletar.escopos_de_tipos_novos(con, Composta(), hoje, None), [])


if __name__ == "__main__":
    unittest.main()


class TestEleicoes(unittest.TestCase):
    from acervo.fontes_extra import TSEEleicoes as Fonte

    def _cargo(self, cd="71773", votos="8224", **muda):
        d = {"ele": "619", "cdabr": cd, "tf": "s", "dt": "06/10/2024",
             "e": {"te": "18043", "c": "14761", "pcn": "81,810120268", "a": "3282", "pan": "18,189879732"},
             "v": {"vv": "14175", "vb": "250", "tvn": "336"},
             "carg": [{"agr": [{"par": [{"sg": "PP", "cand": [
                 {"n": "11", "sqcand": "250001946387", "nm": "FULANO DE TAL", "nmu": "FULANO", "dt": "01/01/1970",
                  "dvt": "Válido", "e": "s", "st": "Eleito", "vap": votos, "pvapn": "58,017636684",
                  "vs": [{"tp": "v", "nm": "VICE DE TAL"}]}]}]}]}]}
        d.update(muda)
        return d

    def _bruto(self, **kw):
        return json.dumps({"codigo_tse": "71773", "eleicao": "619",
                           "cargos": {"prefeito": self._cargo(**kw), "vereador": self._cargo(**kw)}}).encode()

    def test_limpa(self):
        itens = dict(self.Fonte().limpar("2024", self._bruto()))
        self.assertEqual(len(itens), 4)
        c = itens["2024-prefeito-250001946387"]
        self.assertEqual((c["medida"], c["unidade"], c["valor"], c["eleito"], c["vice"], c["data"]),
                         (8224, "votos", None, True, "VICE DE TAL", "2024-10-06"))
        self.assertFalse(any("1970" in str(v) for v in c.values()))      # data de nascimento não é guardada
        t = itens["2024-prefeito-totais"]
        self.assertEqual((t["eleitorado"], t["comparecimento"], t["comparecimento_pct"], t["votos_nulos"]),
                         (18043, 14761, 81.81, 336))

    def test_arquivo_de_outro_municipio_ou_parcial_vira_erro(self):
        for kw in ({"cd": "71650"}, {"tf": "n"}, {"dt": "06/10/2020"}, {"carg": []}):
            with self.assertRaises(ValueError):
                self.Fonte().limpar("2024", self._bruto(**kw))

    def test_codigo_do_municipio_vem_do_cadastro_pelo_ibge(self):
        cadastro = {"abr": [{"cd": "sp", "mu": [{"cd": "71650", "cdi": "3553609", "nm": "TAIÚVA"},
                                                 {"cd": "71773", "cdi": "3553807", "nm": "TAQUARITUBA"}]}]}
        pedidos = []

        def falso(url, **kw):
            pedidos.append(url)
            return json.dumps(cadastro if "config" in url else self._cargo()).encode()

        with mock.patch("acervo.fontes_extra.baixar_url", side_effect=falso):
            j = json.loads(self.Fonte().baixar("2024"))
        self.assertEqual(j["codigo_tse"], "71773")
        self.assertTrue(all("sp71773-" in u for u in pedidos[1:]))
        f = self.Fonte()
        f.ibge = "0000000"
        with mock.patch("acervo.fontes_extra.baixar_url", side_effect=falso):
            with self.assertRaises(ValueError):
                f.baixar("2024")
