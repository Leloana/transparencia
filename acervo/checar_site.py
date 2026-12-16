"""Confere se o site responde de verdade (não só se o processo existe). Usado pelo deploy e pelo vigia.

  python3 -m acervo.checar_site                 # deploy: página inicial, /api, /api/painel e /api/saude, com JSON válido
  python3 -m acervo.checar_site --vivo          # vigia: só quer saber se o servidor atende (503 de ocupado conta como vivo)

Sai com 0 se passou e 1 se não passou, depois de algumas tentativas.
"""
import argparse
import json
import sys
import time
import urllib.error
import urllib.request

# (caminho, tipo esperado, chave obrigatória no JSON)
VERIFICACOES = [
    ("/", "html", None),
    ("/api", "json", "endpoints"),
    ("/api/painel", "json", "metodo"),
    ("/api/saude", "json", "fontes"),
]


def pedir(url, timeout):
    req = urllib.request.Request(url, headers={"User-Agent": "acervo-checar-site"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()


def conferir(base, timeout=30, vivo=False):
    """Lista de problemas (vazia se está tudo certo)."""
    problemas = []
    for caminho, tipo, chave in VERIFICACOES[1:2] if vivo else VERIFICACOES:
        try:
            status, corpo = pedir(base + caminho, timeout)
        except (urllib.error.URLError, TimeoutError, ConnectionError, OSError) as e:
            problemas.append(f"{caminho}: sem resposta ({e})")
            continue
        if vivo:
            if status >= 500 and status != 503:
                problemas.append(f"{caminho}: HTTP {status}")
            continue
        if status != 200:
            problemas.append(f"{caminho}: HTTP {status}")
        elif tipo == "html" and b"</html>" not in corpo:
            problemas.append(f"{caminho}: página incompleta")
        elif tipo == "json":
            try:
                j = json.loads(corpo.decode("utf-8"))
            except ValueError:
                problemas.append(f"{caminho}: JSON inválido")
                continue
            if chave and chave not in j:
                problemas.append(f"{caminho}: falta o campo {chave}")
    return problemas


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--base", default="http://127.0.0.1:8430")
    ap.add_argument("--tentativas", type=int, default=8)
    ap.add_argument("--intervalo", type=float, default=3)
    ap.add_argument("--timeout", type=float, default=30)
    ap.add_argument("--vivo", action="store_true", help="só confere se o servidor atende")
    a = ap.parse_args(argv)
    problemas = []
    for i in range(a.tentativas):
        problemas = conferir(a.base, a.timeout, a.vivo)
        if not problemas:
            print(f"site ok em {a.base}")
            return 0
        if i + 1 < a.tentativas:
            time.sleep(a.intervalo)
    print("site com problema: " + "; ".join(problemas), file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
