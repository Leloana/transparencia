"""Gráficos de colunas em SVG, desenhados no servidor a cada pedido, direto do banco.

Não há imagem guardada nem passo manual: quando a coleta de rotina grava dados novos,
a próxima visita já vê o gráfico atualizado. Sem JavaScript e sem biblioteca externa.
O valor exato aparece ao passar o mouse (título de cada coluna) e na tabela "Ver os números".
"""
import html
import math

# Par conferido para leitores com daltonismo e contraste de 3:1 sobre branco.
CORES = ("#1b64be", "#d9601a")
LARGURA, ALTURA = 720, 230
ESQ, DIR, TOPO, BASE = 70, 8, 12, 26

CSS = """
figure.graf{margin:16px 0;font-family:Arial,Helvetica,sans-serif;font-size:.85em}
figure.graf figcaption{color:#444;margin-bottom:4px}
figure.graf .rolar{overflow-x:auto}
figure.graf svg{display:block;width:100%;min-width:480px;max-width:720px;height:auto}
figure.graf svg text{font:12px Arial,Helvetica,sans-serif;fill:#444}
figure.graf svg path:hover{opacity:.7}
figure.graf .leg{margin-right:16px;white-space:nowrap}
figure.graf .leg i{display:inline-block;width:10px;height:10px;margin-right:5px}
"""


def _br(v, casas=0):
    return f"{v:,.{casas}f}".translate(str.maketrans(",.", ".,"))


def exato(v, dinheiro):
    if v is None:
        return "sem dado"
    if dinheiro:
        return "R$ " + _br(v, 2)
    return _br(v, 0 if float(v).is_integer() else 2)


def _escala(maior):
    """Divisor e sufixo do eixo, um só estilo para todas as marcas."""
    if maior >= 1e9:
        return 1e9, " bi"
    if maior >= 1e6:
        return 1e6, " mi"
    if maior >= 1e4:
        return 1e3, " mil"
    return 1, ""


def _passo(amplitude, marcas=4):
    bruto = amplitude / marcas
    pot = 10 ** math.floor(math.log10(bruto))
    for m in (1, 2, 2.5, 5, 10):
        if bruto <= m * pot:
            return m * pot
    return 10 * pot


def colunas(rotulos, series, dinheiro=False, legenda="", tabela=True, inteiro=False):
    """rotulos: textos do eixo horizontal (anos ou meses).
    series: até duas, [(nome, [valor ou None, ...])]. None é lacuna: não vira zero nem coluna.
    Devolve "" quando não há ao menos dois pontos com valor, para a página não mostrar gráfico vazio."""
    series = [(nome, list(vals)) for nome, vals in series][:len(CORES)]
    todos = [v for _, vals in series for v in vals if v is not None]
    if len(rotulos) < 2 or len(todos) < 2 or not any(todos):
        return ""
    maior, menor = max(0, max(todos)), min(0, min(todos))
    passo = _passo(maior - menor)
    if inteiro:
        passo = max(1, math.ceil(passo))
    topo = math.ceil(maior / passo) * passo
    fundo = math.floor(menor / passo) * passo
    div, sufixo = _escala(max(topo, -fundo))
    casas = 0 if float(passo / div).is_integer() else (1 if float(passo / div * 10).is_integer() else 2)
    alt = ALTURA - TOPO - BASE
    larg = LARGURA - ESQ - DIR

    def y(v):
        return TOPO + (topo - v) / (topo - fundo) * alt

    s = [f'<svg viewBox="0 0 {LARGURA} {ALTURA}" role="img" aria-label="{html.escape(legenda or "Gráfico de colunas")}">']
    v = fundo
    while v <= topo + passo / 2:
        cor = "#999" if abs(v) < passo / 2 else "#e5e5e5"
        texto = ("R$ " if dinheiro else "") + ("0" if abs(v) < passo / 2 else _br(v / div, casas) + sufixo)
        s.append(f'<line x1="{ESQ}" x2="{LARGURA - DIR}" y1="{y(v):.1f}" y2="{y(v):.1f}" stroke="{cor}"/>'
                 f'<text x="{ESQ - 6}" y="{y(v) + 4:.1f}" text-anchor="end">{texto}</text>')
        v += passo
    n, k = len(rotulos), len(series)
    faixa = larg / n
    barra = max(2, min(24, (faixa * 0.8 - 2 * (k - 1)) / k))
    grupo = barra * k + 2 * (k - 1)
    cada = max(1, math.ceil(n / 14))
    zero = y(0)
    for i, rot in enumerate(rotulos):
        x0 = ESQ + faixa * i + (faixa - grupo) / 2
        if i % cada == 0 or i == n - 1 and (n - 1) % cada > cada / 2:
            s.append(f'<text x="{ESQ + faixa * (i + .5):.1f}" y="{ALTURA - 8}" text-anchor="middle">{html.escape(str(rot))}</text>')
        for j, (nome, vals) in enumerate(series):
            val = vals[i] if i < len(vals) else None
            if val is None:
                continue
            x, h = x0 + j * (barra + 2), abs(zero - y(val))
            r = min(4, barra / 2, h)
            if val >= 0:
                d = (f"M{x:.1f},{zero:.1f}v{-(h - r):.1f}q0,{-r:.1f} {r:.1f},{-r:.1f}h{barra - 2 * r:.1f}"
                     f"q{r:.1f},0 {r:.1f},{r:.1f}v{h - r:.1f}z")
            else:
                d = (f"M{x:.1f},{zero:.1f}v{h - r:.1f}q0,{r:.1f} {r:.1f},{r:.1f}h{barra - 2 * r:.1f}"
                     f"q{r:.1f},0 {r:.1f},{-r:.1f}v{-(h - r):.1f}z")
            dica = f"{rot} · {nome} · {exato(val, dinheiro)}" if k > 1 else f"{rot} · {exato(val, dinheiro)}"
            s.append(f'<path d="{d}" fill="{CORES[j]}"><title>{html.escape(dica)}</title></path>')
    s.append("</svg>")
    partes = ['<figure class="graf">']
    if legenda:
        partes.append(f"<figcaption>{html.escape(legenda)}</figcaption>")
    if k > 1:
        partes.append("<div>" + "".join(
            f'<span class="leg"><i style="background:{CORES[j]}"></i>{html.escape(nome)}</span>'
            for j, (nome, _) in enumerate(series)) + "</div>")
    partes.append('<div class="rolar">' + "".join(s) + "</div>")
    if tabela:
        partes.append("<details><summary>Ver os números do gráfico</summary><table><thead><tr><th></th>"
                      + "".join(f'<th class="n">{html.escape(nome)}</th>' for nome, _ in series)
                      + "</tr></thead><tbody>")
        for i, rot in enumerate(rotulos):
            partes.append(f'<tr><td>{html.escape(str(rot))}</td>' + "".join(
                f'<td class="n">{exato(vals[i] if i < len(vals) else None, dinheiro)}</td>'
                for _, vals in series) + "</tr>")
        partes.append("</tbody></table></details>")
    partes.append("</figure>")
    return "".join(partes)
