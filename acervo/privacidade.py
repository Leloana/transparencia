"""Mascaramento de CPF em qualquer texto, na coleta e na saída do site/API.

As origens publicam o CPF de pessoas físicas de dois jeitos: no campo do documento (já tratado em cada
fonte) e dentro do próprio nome do fornecedor ("FULANO DE TAL 12345678909", comum em MEI no TCE-SP e no
PNCP). Este módulo cobre o segundo caso e serve de rede de segurança para o primeiro.

Regra: mostra só os 6 dígitos do meio (***.456.789-**), como o Portal da Transparência federal.
- CPF formatado (123.456.789-09) é mascarado sempre.
- Sequência solta de 11 dígitos só é mascarada se os dígitos verificadores conferem, para não estragar
  telefones, números de processo e outros códigos (a chance de um número qualquer passar é de 1 em 100).
- Dígitos colados a letras ou barras, ou que fazem parte de um número decimal, não são tocados: assim
  hashes, CNPJs, valores e URLs ficam intactos.
"""
import re

# Não pega dígitos colados a letras ou barra (hashes, URLs, CNPJ) nem a parte de um número decimal
# (1.52998224725 ou 52998224725,00). Vírgula ou ponto soltos, como no CSV ou no fim da frase, não impedem.
_BORDA_ANTES = r"(?<![0-9A-Za-z/])(?<!\d[.,])"
_BORDA_DEPOIS = r"(?![0-9A-Za-z/]|[.,]\d)"
_FORMATADO = re.compile(_BORDA_ANTES + r"(\d{3})\.(\d{3})\.(\d{3})-(\d{2})" + _BORDA_DEPOIS)
_CRU = re.compile(_BORDA_ANTES + r"(\d{11})" + _BORDA_DEPOIS)
# Campos com endereço: o mascaramento quebraria o link, e a origem não põe CPF neles.
CAMPOS_URL = frozenset({"link", "sistema_origem", "painel"})


def cpf_valido(d):
    d = re.sub(r"\D", "", d or "")
    if len(d) != 11 or d == d[0] * 11:
        return False
    for n in (9, 10):
        soma = sum(int(d[i]) * (n + 1 - i) for i in range(n))
        if (soma * 10 % 11) % 10 != int(d[n]):
            return False
    return True


def _mascara(d):
    return f"***.{d[3:6]}.{d[6:9]}-**"


def mascarar_texto(s):
    """Troca todo CPF do texto pela forma mascarada. Texto sem CPF volta idêntico."""
    if not isinstance(s, str) or not any(c.isdigit() for c in s):
        return s
    s = _FORMATADO.sub(lambda m: _mascara("".join(m.groups())), s)
    return _CRU.sub(lambda m: _mascara(m.group(1)) if cpf_valido(m.group(1)) else m.group(1), s)


def mascarar_obj(o, chave=None):
    """Aplica mascarar_texto a todas as strings de um dict/lista, menos nos campos de URL."""
    if isinstance(o, str):
        return o if chave in CAMPOS_URL else mascarar_texto(o)
    if isinstance(o, dict):
        return {k: mascarar_obj(v, k) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [mascarar_obj(v, chave) for v in o]
    return o


def tem_cpf(s):
    """True se o texto tem um CPF completo (formatado, ou 11 dígitos com verificadores válidos)."""
    return isinstance(s, str) and mascarar_texto(s) != s


def termo_e_cpf(termo):
    """Um termo de busca que é um CPF completo (com ou sem pontuação)."""
    d = re.sub(r"[.\-\s]", "", termo or "")
    return d.isdigit() and len(d) == 11 and (cpf_valido(d) or bool(_FORMATADO.fullmatch(termo.strip())))
