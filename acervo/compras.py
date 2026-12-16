"""Cruzamentos de compras públicas: PNCP (licitações, contratos, atas, aditivos), TCE-SP e portal municipal."""
import datetime as dt
import json
import re
from collections import Counter, defaultdict

LIMITES_DISPENSA = {
    2024: (119812.02, 59906.02),
    2025: (125451.15, 62725.59),
    2026: (130984.20, 65492.11),
}


def _dias_uteis(inicio_iso, fim_iso):
    """Dias úteis (seg-sex) entre duas datas ISO AAAA-MM-DD (exclui feriados)."""
    if not inicio_iso or not fim_iso:
        return None
    try:
        d1 = dt.date.fromisoformat(inicio_iso[:10])
        d2 = dt.date.fromisoformat(fim_iso[:10])
    except ValueError:
        return None
    if d2 <= d1:
        return 0
    dias = (d2 - d1).days
    semanas, resto = divmod(dias, 7)
    uteis = semanas * 5
    for i in range(resto):
        if (d1 + dt.timedelta(days=i)).weekday() < 5:
            uteis += 1
    return uteis


def _apenas_digitos(s):
    return re.sub(r"\D", "", s or "")


def compras(con, ano=None):
    if ano is not None and not re.fullmatch("[1-9][0-9]{3}", ano):
        raise ValueError("Informe um ano de quatro dígitos")

    licitacoes = []
    contratos = []
    atas = []
    aditivos = []
    portal_lic = []
    diario_lic = []
    tce_pago_cnpj = defaultdict(int)

    for rid, fonte, escopo, data, valor, texto in con.execute("""
        SELECT r.id, r.fonte, r.escopo, r.data, r.valor, v.dados
        FROM registros r JOIN versoes v USING(hash)
        WHERE r.removido = 0
          AND r.fonte IN ('pncp_licitacoes', 'pncp_contratos', 'pncp_atas',
                          'pncp_aditivos', 'prefeitura_licitacoes', 'prefeitura_diario')
        ORDER BY r.data DESC, r.id DESC
    """):
        d = json.loads(texto)
        d["_id"] = rid
        d["_escopo"] = escopo
        if fonte == "pncp_licitacoes":
            licitacoes.append(d)
        elif fonte == "pncp_contratos":
            contratos.append(d)
        elif fonte == "pncp_atas":
            atas.append(d)
        elif fonte == "pncp_aditivos":
            aditivos.append(d)
        elif fonte == "prefeitura_licitacoes":
            portal_lic.append(d)
        elif fonte == "prefeitura_diario":
            cat = (d.get("categoria") or "").lower()
            if "licita" in cat or d.get("processo_ref") or d.get("contrato_ref"):
                diario_lic.append(d)

    def _ano_item(d):
        if d.get("ano"):
            return str(d["ano"])
        if d.get("ano_contrato"):
            return str(d["ano_contrato"])
        if d.get("ano_ata"):
            return str(d["ano_ata"])
        if d.get("data"):
            return d["data"][:4]
        return str(d.get("_escopo") or "")[:4]

    anos_disp = sorted(
        {a for a in (_ano_item(x) for x in (*licitacoes, *contratos, *atas, *aditivos, *portal_lic))
         if re.fullmatch(r"[1-9][0-9]{3}", a)},
        reverse=True,
    )
    ano = ano or (anos_disp[0] if anos_disp else str(dt.date.today().year))

    # Pagamentos TCE-SP no ano selecionado por CNPJ (14 dígitos)
    for valor, texto in con.execute("""
        SELECT r.valor, v.dados FROM registros r JOIN versoes v USING(hash)
        WHERE r.removido = 0 AND r.fonte = 'tce_despesas'
          AND r.data BETWEEN ? AND ?
          AND json_extract(v.dados, '$.evento') = 'Valor Pago'
    """, (f"{ano}-01-01", f"{ano}-12-31")):
        if valor is None:
            continue
        d = json.loads(texto)
        doc = _apenas_digitos(d.get("fornecedor_documento"))
        if len(doc) == 14:
            tce_pago_cnpj[doc] += round(valor * 100)

    # Série resumida por ano
    serie = []
    for a in anos_disp:
        lics_a = [x for x in licitacoes if _ano_item(x) == a]
        cts_a = [x for x in contratos if _ano_item(x) == a]
        ats_a = [x for x in atas if _ano_item(x) == a]
        ads_a = [x for x in aditivos if str(x.get("_escopo") or (x.get("data") or "")[:4]) == a]
        port_a = [x for x in portal_lic if _ano_item(x) == a]
        serie.append({
            "ano": a,
            "licitacoes": len(lics_a),
            "valor_estimado": round(sum(x.get("valor_estimado") or 0 for x in lics_a), 2),
            "valor_homologado": round(sum(x.get("valor_homologado") or 0 for x in lics_a), 2),
            "contratos": len(cts_a),
            "valor_contratado": round(sum((x.get("valor_global") if x.get("valor_global") is not None else x.get("valor_inicial")) or 0 for x in cts_a), 2),
            "atas": len(ats_a),
            "aditivos": len(ads_a),
            "valor_acrescido": round(sum(x.get("valor_acrescido") or 0 for x in ads_a if (x.get("valor_acrescido") or 0) > 0), 2),
            "licitacoes_portal": len(port_a),
        })

    lics_ano = [x for x in licitacoes if _ano_item(x) == ano]
    cts_ano = [x for x in contratos if _ano_item(x) == ano]
    ats_ano = [x for x in atas if _ano_item(x) == ano]
    ads_ano = [x for x in aditivos if str(x.get("_escopo") or (x.get("data") or "")[:4]) == ano]
    port_ano = [x for x in portal_lic if _ano_item(x) == ano]
    diario_ano = [x for x in diario_lic if (x.get("data") or "")[:4] == ano]

    # Por modalidade no ano
    mod_acc = {}
    for x in lics_ano:
        m = x.get("modalidade") or "Não informada"
        row = mod_acc.setdefault(m, {"modalidade": m, "licitacoes": 0, "valor_estimado": 0.0, "valor_homologado": 0.0})
        row["licitacoes"] += 1
        row["valor_estimado"] = round(row["valor_estimado"] + (x.get("valor_estimado") or 0), 2)
        row["valor_homologado"] = round(row["valor_homologado"] + (x.get("valor_homologado") or 0), 2)
    modalidades = sorted(mod_acc.values(), key=lambda r: (-r["licitacoes"], r["modalidade"]))

    # Mapas auxiliares para cruzamentos e alertas (usando todo o PNCP para vincular compras/contratos entre anos)
    compra_por_ctrl = {x["controle_pncp"]: x for x in licitacoes if x.get("controle_pncp")}
    contrato_por_ctrl = {x["controle_pncp"]: x for x in contratos if x.get("controle_pncp")}
    contratos_por_compra = defaultdict(list)
    for c in contratos:
        if c.get("controle_compra"):
            contratos_por_compra[c["controle_compra"]].append(c)
    atas_por_compra = defaultdict(list)
    for a in atas:
        if a.get("controle_compra"):
            atas_por_compra[a["controle_compra"]].append(a)
    aditivos_por_contrato = defaultdict(list)
    for ad in aditivos:
        if ad.get("controle_contrato"):
            aditivos_por_contrato[ad["controle_contrato"]].append(ad)

    # Top fornecedores no ano (PNCP x TCE-SP)
    forn_acc = {}
    nomes_por_cnpj = defaultdict(set)
    cnpjs_valor = defaultdict(float)
    for c in contratos:
        doc = _apenas_digitos(c.get("fornecedor_documento"))
        if c.get("fornecedor_tipo") == "PJ" and len(doc) == 14 and c.get("pessoa"):
            nomes_por_cnpj[doc].add(c["pessoa"])
            cnpjs_valor[doc] += (c.get("valor_global") if c.get("valor_global") is not None else c.get("valor_inicial")) or 0
    for c in cts_ano:
        doc_fmt = c.get("fornecedor_documento") or "Não identificado"
        doc_dig = _apenas_digitos(doc_fmt)
        chave_f = doc_dig if len(doc_dig) == 14 else f"NOME:{c.get('pessoa') or 'Sem nome'}"
        row = forn_acc.setdefault(chave_f, {
            "fornecedor": c.get("pessoa") or "Sem fornecedor",
            "documento": doc_fmt,
            "cnpj_digitos": doc_dig if len(doc_dig) == 14 else None,
            "contratos": 0,
            "valor_contratado": 0.0,
            "aditivos": 0,
            "valor_acrescido": 0.0,
            "pago_tce": round(tce_pago_cnpj[doc_dig] / 100, 2) if len(doc_dig) == 14 and doc_dig in tce_pago_cnpj else None,
        })
        row["contratos"] += 1
        v_ct = c.get("valor_global") if c.get("valor_global") is not None else c.get("valor_inicial")
        row["valor_contratado"] = round(row["valor_contratado"] + (v_ct or 0), 2)
        for ad in aditivos_por_contrato.get(c.get("controle_pncp"), ()):
            row["aditivos"] += 1
            if (ad.get("valor_acrescido") or 0) > 0:
                row["valor_acrescido"] = round(row["valor_acrescido"] + ad["valor_acrescido"], 2)
    fornecedores = sorted(forn_acc.values(), key=lambda r: (-r["valor_contratado"], -r["contratos"]))[:30]

    # Alertas determinísticos
    alertas = []

    def add_alerta(tipo, titulo, controle, valor, descricao, rid, link):
        alertas.append({
            "tipo": tipo, "titulo": titulo, "controle": controle,
            "valor": round(valor, 2) if isinstance(valor, (int, float)) else None,
            "descricao": descricao, "registro_id": rid, "link": link,
        })

    # 1. Dispensa acima do limite do inciso declarado (Art. 75, I e II)
    ano_int = int(ano)
    lim_i, lim_ii = LIMITES_DISPENSA.get(ano_int, LIMITES_DISPENSA[max(LIMITES_DISPENSA)])
    for x in lics_ano:
        amparo = x.get("amparo_legal") or ""
        m_inc = re.search(r"Art\.\s*75,\s*(I{1,2})\b", amparo)
        if not m_inc:
            continue
        inciso = m_inc.group(1)
        limite = lim_i if inciso == "I" else lim_ii
        vmax = max(x.get("valor_homologado") or 0, x.get("valor_estimado") or 0)
        if vmax > limite:
            add_alerta(
                "dispensa_acima_limite",
                "Dispensa acima do limite do inciso declarado",
                x.get("controle_pncp"), vmax,
                f"Art. 75, {inciso}: limite R$ {limite:,.2f}; processo com R$ {vmax:,.2f}. {(x.get('objeto') or '')[:120]}",
                x["_id"], x.get("link"),
            )

    # 2. Homologado sem contrato (fora SRP e concessionárias)
    for x in lics_ano:
        hom = x.get("valor_homologado") or 0
        obj = x.get("objeto") or ""
        if hom > 0 and not x.get("srp_registro_de_precos") and "concession" not in obj.lower():
            if not contratos_por_compra.get(x.get("controle_pncp")):
                add_alerta(
                    "homologado_sem_contrato",
                    "Homologado sem contrato no PNCP",
                    x.get("controle_pncp"), hom,
                    f"{x.get('modalidade')}: homologado R$ {hom:,.2f} sem contrato vinculado. {obj[:120]}",
                    x["_id"], x.get("link"),
                )

    # 3. Prazos Art. 94 + contrato antes do processo + vigência zero + divergência do homologado
    for c in cts_ano:
        v_glob = c.get("valor_global") if c.get("valor_global") is not None else c.get("valor_inicial")
        compra = compra_por_ctrl.get(c.get("controle_compra"))
        if compra:
            uteis = _dias_uteis(c.get("data"), c.get("publicado_pncp"))
            mod = compra.get("modalidade") or ""
            prazo = 10 if mod in ("Dispensa", "Inexigibilidade") else 20
            if uteis is not None and uteis > prazo:
                add_alerta(
                    "contrato_prazo_art94",
                    "Contrato publicado fora do prazo (art. 94)",
                    c.get("controle_pncp"), v_glob,
                    f"{c.get('pessoa')}: assinado {c.get('data')}, publicado {(c.get('publicado_pncp') or '')[:10]} "
                    f"({uteis} dias úteis seg-sex; prazo {prazo}).",
                    c["_id"], c.get("link"),
                )
            if c.get("data") and compra.get("data"):
                try:
                    d_ass = dt.date.fromisoformat(c["data"][:10])
                    d_pub = dt.date.fromisoformat(compra["data"][:10])
                    antes = (d_pub - d_ass).days
                    if antes > 7:
                        add_alerta(
                            "contrato_antes_publicacao_compra",
                            "Contrato assinado antes da publicação do processo",
                            c.get("controle_pncp"), v_glob,
                            f"{c.get('pessoa')}: assinado {c['data']}, processo publicado {antes} dias depois ({compra['data']}).",
                            c["_id"], c.get("link"),
                        )
                except ValueError:
                    pass
        if c.get("vigencia_inicio") and c.get("vigencia_fim") and c["vigencia_fim"] <= c["vigencia_inicio"]:
            add_alerta(
                "vigencia_zero",
                "Contrato com vigência de zero dias ou invertida",
                c.get("controle_pncp"), v_glob,
                f"{c.get('pessoa')}: vigência de {c['vigencia_inicio']} a {c['vigencia_fim']}.",
                c["_id"], c.get("link"),
            )

    for x in lics_ano:
        hom = x.get("valor_homologado") or 0
        cts_c = contratos_por_compra.get(x.get("controle_pncp"), [])
        if hom > 0 and not x.get("srp_registro_de_precos") and len(cts_c) == 1:
            c = cts_c[0]
            if not aditivos_por_contrato.get(c.get("controle_pncp")):
                v_glob = c.get("valor_global") or 0
                dif = v_glob - hom
                if v_glob > 0 and abs(dif) >= 1.0:
                    add_alerta(
                        "contrato_diverge_homologado",
                        "Contrato com valor diferente do homologado",
                        c.get("controle_pncp"), dif,
                        f"{c.get('pessoa')}: homologado R$ {hom:,.2f}, contrato R$ {v_glob:,.2f} (diferença R$ {dif:,.2f}).",
                        c["_id"], c.get("link"),
                    )

    # 4. Aditivos > 25% do valor inicial
    for ad in ads_ano:
        acr = ad.get("valor_acrescido") or 0
        v_ini = ad.get("valor_inicial_contrato") or 0
        if acr > 0 and v_ini > 0:
            pct = acr / v_ini
            if pct > 0.25 and "prorroga" not in (ad.get("objeto") or "").lower():
                add_alerta(
                    "aditivo_acima_25pct",
                    "Aditivo acima de 25% do valor inicial",
                    ad.get("controle_contrato"), acr,
                    f"{ad.get('pessoa')}: acréscimo de R$ {acr:,.2f} ({pct:.0%} sobre R$ {v_ini:,.2f}; teto geral 25%, reforma 50%).",
                    ad["_id"], ad.get("link"),
                )

    # 5. Mesmo CNPJ com múltiplas razões sociais (global no PNCP, exibido no painel)
    for cnpj, nomes in sorted(nomes_por_cnpj.items()):
        if len(nomes) > 1:
            add_alerta(
                "cnpj_multiplos_nomes",
                "Mesmo CNPJ com razões sociais distintas no PNCP",
                cnpj, cnpjs_valor[cnpj],
                " / ".join(sorted(nomes)),
                None, None,
            )

    contagem_alertas = dict(Counter(a["tipo"] for a in alertas))

    # Conciliação Portal Municipal x PNCP
    portal_por_proc = {p.get("processo"): p for p in port_ano if p.get("processo")}
    diario_por_proc = defaultdict(list)
    for m in diario_ano:
        if m.get("processo_ref"):
            diario_por_proc[m["processo_ref"]].append(m)

    vinculos_portal = []
    for x in lics_ano:
        proc = x.get("processo")
        if not proc:
            continue
        p_norm = proc.lstrip("0")
        p_item = portal_por_proc.get(proc) or portal_por_proc.get(p_norm)
        d_itens = diario_por_proc.get(proc) or diario_por_proc.get(p_norm) or []
        if p_item or d_itens:
            vinculos_portal.append({
                "processo": proc,
                "pncp_id": x["_id"],
                "pncp_titulo": x.get("titulo"),
                "portal_id": p_item["_id"] if p_item else None,
                "diario_ids": [m["_id"] for m in d_itens[:3]],
            })

    pncp_itens = []
    for rid, texto in con.execute("""
        SELECT r.id, v.dados FROM registros r JOIN versoes v USING(hash)
        WHERE r.removido = 0 AND r.fonte = 'pncp_itens'
          AND json_extract(v.dados, '$.ano') = ?
        ORDER BY r.valor DESC, r.id
    """, (int(ano),)):
        it = json.loads(texto)
        pncp_itens.append({
            "registro_id": rid,
            "compra": f"{it.get('ano_compra')}/{it.get('sequencial_compra')}",
            "descricao": it.get("descricao"),
            "unidade_medida": it.get("unidade_medida"),
            "quantidade": it.get("quantidade"),
            "valor_unitario_homologado": it.get("valor_unitario_homologado"),
            "valor_total_homologado": it.get("valor_total_homologado"),
            "valor_total_estimado": it.get("valor_total_estimado"),
            "fornecedor": it.get("pessoa"),
        })

    itens_hom = [x for x in pncp_itens if x["valor_total_homologado"] is not None]
    itens_resumo = {
        "total_itens": len(pncp_itens),
        "itens_homologados": len(itens_hom),
        "valor_homologado_total": round(sum(x["valor_total_homologado"] for x in itens_hom), 2),
        "top_itens_valor": itens_hom[:15],
    } if pncp_itens else None

    return {
        "ano": ano,
        "anos": anos_disp,
        "municipio_ibge": "3553807",
        "moeda": "BRL",
        "serie": serie,
        "modalidades": modalidades,
        "fornecedores": fornecedores,
        "alertas": alertas,
        "alertas_por_tipo": contagem_alertas,
        "itens_resumo": itens_resumo,
        "conciliacao_portal": {
            "pncp_licitacoes": len(lics_ano),
            "pncp_contratos": len(cts_ano),
            "pncp_atas": len(ats_ano),
            "pncp_aditivos": len(ads_ano),
            "portal_licitacoes": len(port_ano),
            "diario_materias_licitacao": len(diario_ano),
            "processos_vinculados": len(vinculos_portal),
            "amostra_vinculos": vinculos_portal[:25],
        },
        "metodo": (
            "Cruza licitações, contratos, atas e termos aditivos do PNCP (CNPJ 46.634.218/0001-07) "
            "com pagamentos (Valor Pago) do TCE-SP e publicações do portal/Diário Oficial da Prefeitura. "
            "Alertas são pontos objetivos de conferência nos autos (Lei 14.133/2021), não prova de irregularidade. "
            "Dias úteis do art. 94 contam apenas segunda a sexta-feira, sem descontar feriados locais/nacionais."
        ),
    }
