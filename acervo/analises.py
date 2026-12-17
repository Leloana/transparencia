"""Cálculos sobre uma única versão do acervo. Valores pagos acumulados em centavos."""
import datetime as dt
import hashlib
import json
import re
from collections import Counter, defaultdict
from statistics import median

from .fontes import sem_acento
from .privacidade import mascarar_obj
from .resumos import centavos

BRASILIA = dt.timezone(dt.timedelta(hours=-3))

CATALOGO = {
    "fornecedores": ("Fornecedores e credores", "CNPJ completo. Inclui órgãos públicos. Pagamentos mensais do TCE em todos os órgãos, sem somar contratos ou itens do PNCP."),
    "contratos": ("Contratos e aditivos", "PNCP. O valor global é o publicado. O TCE liga pagamentos à compra, sem identificar necessariamente o contrato."),
    "precos": ("Histórico de preços", "Itens do PNCP por descrição e unidade iguais, ignorando caixa e espaços. Preços unitários nominais homologados. Confira marca, embalagem, escala e condições."),
    "concentracao": ("Concentração de pagamentos", "Participação no total pago a CNPJs identificados. Inclui órgãos públicos. Áreas e modalidades usam o arquivo anual do TCE, em recortes separados."),
    "orcamento": ("Execução orçamentária", "Siconfi, RREO do último bimestre disponível de cada ano. Valores acumulados, sem somar etapas."),
    "mudancas": ("Radar de mudanças", "Eventos por dia de coleta em horário de Brasília. Inclusões históricas não indicam atos praticados no dia."),
    "verificacoes": ("Pontos para conferir", "Triagem automática. Verifique os registros originais antes de concluir. Os sinais não comprovam irregularidade."),
    "indicadores": ("Indicadores municipais", "DCA, IBGE, INEP e SUS. Razões entre gasto e produção são referências agregadas, não custos unitários."),
    "regiao": ("Histórico regional", "Média simples dos municípios com valor no período. Posição em ordem decrescente de valor, sem julgamento de desempenho."),
    "relatorios": ("Relatórios mensais", "TCE mensal. Variação por data do pagamento. Diferença de fluxos por competência do TCE. Estornos podem ser lançados em outro mês. O último mês pode ser parcial."),
}


def dinheiro(v):
    if v is None:
        return "sem informação"
    return "R$ " + f"{v:,.2f}".translate(str.maketrans(".,", ",."))


def cnpj(doc):
    digitos = re.sub(r"\D", "", doc or "")
    if len(digitos) == 14 and len(set(digitos)) > 1 and "*" not in doc:
        return digitos


def pct(a, b):
    return round(100 * a / b, 2) if a is not None and b else None


def chave(*partes):
    return hashlib.sha256(json.dumps(partes, ensure_ascii=False).encode()).hexdigest()[:24]


def ativos(src, fonte):
    for rid, texto in src.execute("""SELECT r.id,v.dados FROM registros r JOIN versoes v USING(hash)
            WHERE r.removido=0 AND r.fonte=? ORDER BY r.data,r.id""", (fonte,)):
        yield rid, mascarar_obj(json.loads(texto))


def ranking(valores, nomes, limite=20):
    return [dict(cnpj=k, nome=nomes.get(k), pago=v/100) for k, v in valores.most_common(limite)]


def fornecedores(pub, src, hoje, salvar, aviso):
    nomes, mensais, contratos, itens = {}, defaultdict(list), defaultdict(list), defaultdict(list)
    grupos, areas, pagamentos = defaultdict(Counter), defaultdict(Counter), defaultdict(list)
    totais, meses = Counter(), defaultdict(Counter)
    for r in pub.execute("SELECT * FROM pagamento_mensal ORDER BY mes,id_registro"):
        mes, orgao, v = r["mes"], r["orgao"], r["centavos"]
        totais[mes] += v
        k = cnpj(r["documento"])
        if not k:
            continue
        nomes[k] = r["fornecedor"] or nomes.get(k, k)
        meses[mes][k] += v
        mensais[k].append(dict(mes=mes, orgao=orgao, pago=v/100, eventos=r["eventos"], registro=r["id_registro"]))
        grupos[mes[:4], "Todos", "TCE mensal"][k] += v
        grupos[mes[:4], "Órgão", orgao][k] += v
    for r in pub.execute("""SELECT ano,orgao,empenho,funcao,modalidade_licitacao,licitacao_id,
            fornecedor_documento,fornecedor,data,valor,id_registro FROM despesa_evento
            WHERE evento='Valor Pago' AND valor IS NOT NULL ORDER BY data,id_registro"""):
        k = cnpj(r["fornecedor_documento"])
        if not k:
            continue
        nomes.setdefault(k, r["fornecedor"] or k)
        v = centavos(r["valor"])
        for campo, tipo in (("funcao", "Área"), ("modalidade_licitacao", "Modalidade")):
            grupos[str(r["ano"]), tipo, r[campo] or "Não informada"][k] += v
        areas[k][r["ano"], r["funcao"]] += v
        if r["licitacao_id"]:
            pagamentos[r["licitacao_id"], k].append(dict(data=r["data"], pago=r["valor"], orgao=r["orgao"],
                                                        empenho=r["empenho"], registro=r["id_registro"]))
    termos = defaultdict(list)
    for t in pub.execute("SELECT * FROM aditivo ORDER BY data"):
        if t["controle_contrato"]:
            termos[t["controle_contrato"]].append(dict(t))
    lista = [dict(c) for c in pub.execute("SELECT * FROM contrato ORDER BY data_assinatura")]
    pares = Counter((r["licitacao_id"], cnpj(r["fornecedor_documento"])) for r in lista)
    cancelados = {d.get("controle_pncp") for _, d in ativos(src, "pncp_contratos") if d.get("cancelado")}
    for r in lista:
        ctrl = r["controle_pncp"]
        lid, k = r["licitacao_id"], cnpj(r["fornecedor_documento"])
        ad = termos.get(ctrl, [])
        fim = next((t["vigencia_fim"] for t in reversed(ad) if t["vigencia_fim"]), r["vigencia_fim"])
        dias = (dt.date.fromisoformat(fim[:10]) - hoje).days if fim else None
        if ctrl in cancelados:
            dias = None
        nome = r["fornecedor"] or "Fornecedor não informado"
        id_ = ctrl or f"registro-{r['id_registro']}"
        titulo = f"{r['numero'] or id_} · {nome}"
        if k:
            nomes.setdefault(k, nome)
            contratos[k].append(dict(contrato=id_, compra=lid, numero=r["numero"], global_publicado=r["valor_global"],
                                     fim=fim, aditivos=len(ad), registro=r["id_registro"]))
        candidatos = pagamentos[lid, k] if lid and k and pares[lid, k] == 1 else []
        salvar("contratos", id_, titulo, f"{dinheiro(r['valor_global'])} · {len(ad)} termos · {r['objeto'] or ''}",
               (r["data_assinatura"] or "")[:4], r["id_registro"], contrato=r, cnpj=k, compra=lid, termos=ad,
               fim_informado=fim, cancelado=ctrl in cancelados, dias_ate_fim=dias,
               pagamentos_candidatos=candidatos, pago_confirmado=None,
               criterio="Compra e CNPJ iguais com um único contrato nesse par. Datas e objeto ainda exigem conferência.",
               contratos_no_par=pares[lid, k] if lid and k else None)
        if dias is not None and 0 <= dias <= 90:
            faixa = next(n for n in (30, 60, 90) if dias <= n)
            aviso("vencimento", titulo, f"Fim informado em {fim}, dentro de {faixa} dias. Confira prorrogações.",
                  contrato=id_, registro=r["id_registro"], dias=dias)
        if len(ad) >= 2:
            aviso("termos", titulo, f"{len(ad)} termos vinculados. Confira objeto, prazo e valores.",
                  contrato=id_, registro=r["id_registro"])
    precos(src, pub, itens, nomes, salvar, aviso)
    soma = sum(totais.values())
    for k, nome in nomes.items():
        anos = Counter()
        for m in mensais[k]:
            anos[m["mes"][:4]] += centavos(m["pago"])
        total = sum(anos.values()) if anos else None
        valor = total/100 if total is not None else None
        salvar("fornecedores", k, nome, f"{k} · Pago {dinheiro(valor)} · {len(contratos[k])} contratos",
               None, total or 0, cnpj=k, pago=valor, participacao_pct=pct(total, soma),
               anos=[dict(ano=a, pago=v/100) for a, v in sorted(anos.items())], meses=mensais[k],
               areas_arquivo_anual=[dict(ano=a, area=f, pago=v/100) for (a, f), v in areas[k].most_common()],
               contratos=contratos[k], aditivos=sum(c["aditivos"] for c in contratos[k]),
               compras_com_item_homologado=len({i["compra"] for i in itens[k] if i["compra"]}), itens=itens[k])
    for (ano, tipo, nome), valores in grupos.items():
        total = sum(valores.values())
        top = ranking(valores, nomes)
        partes = {f"top_{n}_pct": pct(sum(v for _, v in valores.most_common(n)), total) for n in (5, 10, 20)}
        salvar("concentracao", chave(ano, tipo, nome), f"{ano} · {tipo} · {nome}",
               f"{len(valores)} CNPJs · {dinheiro(total/100)} · 5 maiores {partes['top_5_pct']}%",
               ano, int(ano)*10**14 + total, total_pago=total/100, credores=len(valores), maiores=top, **partes)
    return totais, meses, nomes


def precos(src, pub, itens, nomes, salvar, aviso):
    compras = dict(pub.execute("SELECT id_registro,licitacao_id FROM item"))
    grupos = defaultdict(list)
    for rid, d in ativos(src, "pncp_itens"):
        lid = compras.get(rid)
        k = cnpj(d.get("fornecedor_documento"))
        if k and d.get("tem_resultado"):
            nomes.setdefault(k, d.get("pessoa") or k)
            itens[k].append(dict(compra=lid, item=d.get("numero_item"), descricao=d.get("descricao"),
                                 total_homologado=d.get("valor_total_homologado"), registro=rid))
        desc, un = (" ".join((d.get(c) or "").split()).casefold() for c in ("descricao", "unidade_medida"))
        if not desc or not un or len(desc) >= 600:
            continue
        for x in d.get("resultados_detalhe") or [d]:
            preco = x.get("valor_unitario_homologado")
            if not isinstance(preco, (int, float)) or preco <= 0:
                continue
            grupos[desc, un].append(dict(data=d.get("data"), compra=lid, item=d.get("numero_item"),
                fornecedor=x.get("fornecedor") or d.get("pessoa"), quantidade=x.get("quantidade"),
                preco_unitario=preco, estimado=d.get("valor_unitario_estimado"), registro=rid))
    for (desc, un), serie in grupos.items():
        valores = [r["preco_unitario"] for r in serie]
        distintos = {r["compra"] for r in serie if r["compra"]}
        med = median(valores)
        titulo = f"{desc} · {un}"
        id_ = chave(desc, un)
        salvar("precos", id_, titulo, f"{len(serie)} preços · mediana {dinheiro(med)}", None, len(serie),
               unidade=un, minimo=min(valores), mediana=med, maximo=max(valores), compras_distintas=len(distintos),
               historico=serie)
        if len(distintos) >= 3 and max(valores) >= 1.5 * med:
            alto = max(serie, key=lambda r: r["preco_unitario"])
            aviso("preco", titulo, "Preço pelo menos 50% acima da mediana em grupo com três ou mais compras. "
                  "Verifique especificação, data, quantidade e condições.", preco=id_, registro=alto["registro"],
                  maximo=max(valores), mediana=med)


def orcamentos(src, salvar):
    periodos = defaultdict(dict)
    for rid, d in ativos(src, "tesouro_fiscal"):
        ind, periodo = d.get("indicador") or "", d.get("periodo_referencia") or ""
        if ind.startswith(("rreo_", "loa_")) and d.get("ano"):
            periodos[str(d["ano"]), periodo][ind] = dict(indicador=ind, valor=d.get("medida"), registro=rid)
    for (ano, periodo), contas in periodos.items():
        def valor(k):
            return contas.get(k, {}).get("valor")
        dot = valor("loa_dotacao_atualizada")
        pago = valor("rreo_despesa_paga")
        etapas = [dict(etapa=k, valor=valor("rreo_despesa_"+k), percentual=pct(valor("rreo_despesa_"+k), dot))
                  for k in ("empenhada", "liquidada", "paga")]
        salvar("orcamento", ano+"-"+periodo, f"{ano} · {periodo}",
               f"Dotação atualizada {dinheiro(dot)} · pago {dinheiro(pago)}", ano, int(ano),
               periodo=periodo, dotacao_inicial=valor("loa_dotacao_inicial"), dotacao_atualizada=dot,
               receita_prevista=valor("loa_receita_prevista"), receita_realizada=valor("rreo_receita_realizada"),
               percentual_pago=pct(pago, dot), etapas=etapas, contas=list(contas.values()))


def relatorios(totais, meses, nomes, salvar, aviso, paineis):
    competencias = {m["mes"]: m for d in paineis.values() for m in d["meses"]}
    for mes, total in sorted(totais.items()):
        ano = mes[:4]
        anterior = str(int(ano)-1) + mes[4:]
        antes = totais.get(anterior)
        comp = competencias.get(mes, {})
        rec, pago = comp.get("receita"), comp.get("pago")
        variacao = pct(total-antes, antes) if antes is not None else None
        diferencas = []
        if antes is not None:
            for k in meses[mes].keys() | meses[anterior].keys():
                a, b = meses[mes].get(k), meses[anterior].get(k)
                if a is not None and b is not None:
                    diferencas.append(dict(cnpj=k, nome=nomes[k], pago=a/100, anterior=b/100, diferenca=(a-b)/100))
            diferencas.sort(key=lambda r: (-abs(r["diferenca"]), r["cnpj"]))
        texto = f"Pagamentos por data de {dinheiro(total/100)}. Por competência, receita de {dinheiro(rec)} e pagamentos de {dinheiro(pago)}."
        if variacao is not None:
            texto += f" Variação dos pagamentos em relação a {anterior} de {variacao:+.2f}%."
        salvar("relatorios", mes, mes, texto, ano, int(mes.replace("-", "")), pago=total/100,
               receita_competencia=rec, pago_competencia=pago,
               diferenca_fluxos=round(rec-pago, 2) if rec is not None and pago is not None else None,
               ajuste_data_competencia=round(pago-total/100, 2) if pago is not None else None,
               mesmo_mes_anterior=antes/100 if antes is not None else None, variacao_pct=variacao,
               maiores_credores=ranking(meses[mes], nomes), maiores_variacoes_com_cnpj_nos_dois_meses=diferencas[:20])
        if variacao is not None and variacao >= 30:
            aviso("variacao", mes, f"Pagamentos pelo menos 30% acima de {anterior}. Confira calendário e cobertura.",
                  relatorio=mes, variacao_pct=variacao)


def mudancas(src, hoje, salvar):
    # Agrupa todas as execuções. Só expõe amostras de inclusões para não duplicar a base.
    grupos = defaultdict(Counter)
    recentes = defaultdict(list)
    for inicio, fonte, tipo, n in src.execute("""SELECT x.inicio,x.fonte,e.tipo,count(*) FROM execucoes x
            JOIN eventos e ON e.execucao_id=x.id GROUP BY x.id,e.tipo"""):
        dia = dt.datetime.fromisoformat(inicio).astimezone(BRASILIA).date()
        grupos[dia][fonte, tipo] += n
    limite = (hoje-dt.timedelta(days=30)).isoformat()
    for r in src.execute("""SELECT x.inicio,x.fonte,e.tipo,e.registro_id,e.execucao_id,
            json_extract(a.dados,'$.valor'),json_extract(b.dados,'$.valor')
            FROM execucoes x JOIN eventos e ON e.execucao_id=x.id
            LEFT JOIN versoes a ON a.hash=e.hash_antes LEFT JOIN versoes b ON b.hash=e.hash_depois
            WHERE x.inicio>=? AND e.tipo!='novo' ORDER BY e.id DESC""", (limite,)):
        dia = dt.datetime.fromisoformat(r[0]).astimezone(BRASILIA).date()
        if len(recentes[dia]) < 200:
            recentes[dia].append(dict(fonte=r[1], evento=r[2], registro=r[3], execucao=r[4], antes=r[5], depois=r[6]))
    for dia, g in grupos.items():
        salvar("mudancas", dia.isoformat(), dia.isoformat(), f"{sum(g.values())} eventos em {len({k[0] for k in g})} fontes",
               str(dia.year), dia.toordinal(), eventos=[dict(fonte=f, evento=t, quantidade=n) for (f, t), n in sorted(g.items())],
               amostra_alteracoes=recentes[dia], criterio="Até 200 eventos que não sejam inclusões por dia nos últimos 30 dias.")
    for dias in (1, 7, 30):
        inicio = hoje - dt.timedelta(days=dias-1)
        g = Counter()
        for dia, valores in grupos.items():
            if inicio <= dia <= hoje:
                g.update(valores)
        salvar("mudancas", f"{dias}d", f"Últimos {dias} dias" if dias > 1 else "Hoje", f"{sum(g.values())} eventos",
               str(hoje.year), 10000000-dias, de=inicio.isoformat(), ate=hoje.isoformat(),
               eventos=[dict(fonte=f, evento=t, quantidade=n) for (f, t), n in sorted(g.items())])


def indicadores(paineis, servicos, regioes, salvar):
    for r in servicos.get("serie", []):
        ano = r["ano"]
        cidade = paineis.get(ano, {})
        pop = cidade.get("populacao")
        quadro = (r["quadro"] or {}).get("servidores")
        def razao(v, base):
            return round(v/base, 2) if base and v is not None else None
        gastos = [dict(area=k, pago=v["medida"], por_habitante=razao(v["medida"], pop),
                       registro=v.get("registro")) for k, v in r["pagamentos"].items()]
        consultas = r["procedimentos"].get("0301010064") if len(r["meses_sus"]) == 12 else None
        salvar("indicadores", ano, f"Taquarituba · {ano}",
               f"População {pop or 'indisponível'} · {len(r['meses_sus'])} meses do SUS", ano, int(ano),
               populacao=pop, folha=r["folha"], servidores=quadro,
               servidores_por_mil=razao(quadro*1000 if quadro is not None else None, pop),
               consultas_ano=consultas, consultas_por_mil=razao(consultas*1000 if consultas is not None else None, pop),
               matriculas_infantil=r["matriculas_infantil"], educacao_infantil_por_matricula=r["infantil_por_matricula"],
               atencao_basica_por_consulta=r["atencao_basica_por_consulta_primaria"],
               ideb_1_a_5=r["ideb_1_a_5"], gastos=gastos, fontes=f"/servicos?ano={ano}")
    historico = defaultdict(list)
    for ano, d in sorted(regioes.items()):
        for ind in d["metricas"]:
            if ind.startswith("cnes_") or "_censo_" in ind:
                continue  # a edição mais recente não é uma série anual
            valores = {m["nome"]: m["indicadores"].get(ind) for m in d["municipios"]}
            validos = [v for v in valores.values() if v is not None]
            if not validos:
                continue
            taq = valores["Taquarituba"]
            media = sum(validos)/len(validos) if len(validos) >= 2 else None
            pos = 1+sum(v > taq for v in validos) if taq is not None and media is not None else None
            historico[ind].append(dict(ano=ano, **valores, municipios=len(validos),
                media=round(media, 2) if media is not None else None, posicao_taquarituba=pos,
                diferenca_da_media_pct=pct(taq-media, media) if taq is not None and media is not None else None,
                meses=d["meses_sus_referencia"] if ind.startswith("consultas") else None, fontes=f"/regiao?ano={ano}"))
    for ind, serie in historico.items():
        meta = next(d["metricas"][ind] for d in regioes.values() if ind in d["metricas"])
        salvar("regiao", ind, meta["nome"], f"{serie[0]['ano']} a {serie[-1]['ano']} · {meta['unidade']}",
               None, len(serie), unidade=meta["unidade"], serie=serie)


def verificacoes(pub, aviso):
    for r in pub.execute("SELECT * FROM alerta"):
        aviso(r["tipo"], r["titulo"], r["prova"], evidencia=dict(r))
    for r in pub.execute("SELECT * FROM ficha WHERE status='acima'"):
        aviso("pago_acima", r["licitacao_id"], "Pago supera o homologado em mais de 1%. Confira aditivos "
              "e vínculos de certeza média.", compra=r["licitacao_id"], comparacao=dict(r))
    grupos = defaultdict(list)
    for r in pub.execute("SELECT * FROM licitacao WHERE origem='pncp' AND objeto IS NOT NULL"):
        objeto = " ".join(sem_acento(r["objeto"]).split())
        if objeto and r["abertura_propostas"]:
            grupos[objeto].append(r)
    for objeto, rows in grupos.items():
        rows.sort(key=lambda r: r["abertura_propostas"])
        repetidas = []
        for a, b in zip(rows, rows[1:]):
            datas = [dt.date.fromisoformat(r["abertura_propostas"][:10]) for r in (a, b)]
            if (datas[1]-datas[0]).days <= 30:
                repetidas.append(dict(compra=a["licitacao_id"], outra_compra=b["licitacao_id"],
                                      dias=(datas[1]-datas[0]).days))
        if repetidas:
            aviso("objeto_repetido", objeto, "Aberturas com o mesmo objeto em até 30 dias. "
                  "Confira lotes, republicações e tentativas sem resultado.", pares=repetidas)


def gerar(src, pub, hoje, salvar, paineis, servicos, regioes, compras=()):
    vistos = set()
    def aviso(tipo, titulo, texto, **dados):
        id_ = chave(tipo, titulo, texto, dados)
        if id_ in vistos:
            return
        vistos.add(id_)
        salvar("verificacoes", id_, titulo, texto, None,
               int(tipo == "pago_acima"), regra=tipo, **dados)
    totais, meses, nomes = fornecedores(pub, src, hoje, salvar, aviso)
    relatorios(totais, meses, nomes, salvar, aviso, paineis)
    orcamentos(src, salvar)
    indicadores(paineis, servicos, regioes, salvar)
    mudancas(src, hoje, salvar)
    verificacoes(pub, aviso)
    for d in compras:
        for a in d["alertas"]:
            aviso(a["tipo"], a["titulo"], a["descricao"], ano_referencia=d["ano"],
                  registro=a.get("registro_id"), evidencia=a, fontes="/compras?ano="+str(d["ano"]))
    return totais
