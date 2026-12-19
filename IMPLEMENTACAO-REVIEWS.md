# Implementação das revisões de 16/12/2026

Revisões de origem: `review-codex.md` (Codex) e `review-lead.md` (Lead), ambas sobre o commit `c847ee0`. Os dois
arquivos não foram alterados. Nada foi commitado, enviado ao GitHub ou instalado no servidor.

## Resumo executivo

- **Achados:** Codex trouxe 9 achados e 3 melhorias; o Lead, 14 achados e 5 sugestões. Quatro achados coincidem nas
  duas revisões (C1≈L5/L6, C3≈L3, C4≈L2, C8≈L11), e C5 cruza em parte com L9 (ausente virando zero). Durante o
  trabalho apareceram mais 9 problemas (P1 a P9).
- **Resultado:** os 23 achados foram confirmados, 21 deles inteiros. C9 foi confirmado em parte: a paginação do PNCP
  e a quantidade e largura de linhas das obras foram corrigidas; a paginação da Câmara fica pendente de verificação.
  L1 foi corrigido na coleta, na saída e na busca, mas o histórico guardado ainda tem CPF. Na L7 entrou a ligação
  entre os eventos do mesmo empenho, e a troca da chave ficou no TODO. Nenhum achado foi falso positivo.
- **Testes:** antes, 84 testes passando. Agora, `python -B -W error -m unittest` roda 128 testes OK (1 pulado no
  Windows: a trava com `fcntl` só roda no Linux). `bash -n` passa nos três `.sh`.
- **Dados históricos:** nada foi reescrito. Os números do painel em produção não mudam: a validação numa cópia do banco
  local deu o mesmo total de 2025 (receita R$ 196.012.198,39 e pago R$ 172.375.791,27, iguais à conferência oficial do
  Lead). Três coisas pedem ação manual depois do deploy: recoletar `pncp_itens`, opcionalmente limpar o índice de busca e
  guardar o selo fora do servidor (ver "Atualização segura").
- **Pronto para deploy:** sim, depois do commit autorizado. O esquema do banco não muda, então o código antigo continua
  abrindo o banco novo e vice-versa.

## Tabela consolidada

Gravidade: Crítica, Alta, Média, Baixa. Status: Corrigido, Parcial, Pendente, TODO.

| ID | Origem | Apontamento | Gravidade | Diagnóstico | Correção | Teste | Status |
|---|---|---|---|---|---|---|---|
| C1 | Ambos (C1, L5, L6) | Perder metade da coleta apagava metade do período; recusa de remoção chegava depois de gravar alterações e novos; fontes com menos de 10 itens ficavam sem proteção | Crítica | Confirmado: reproduzido com 50% exatos, com 3 de 20 e com 4 de 9 | `conferir()` roda antes de qualquer gravação e recusa o período inteiro quando 50% ou mais dos ativos (com pelo menos 2) não vieram; resposta vazia nunca remove; `MIN_PARA_LIMITE` saiu | `TestColetaIncompleta` (10 testes) | Corrigido |
| C2 | Codex | Merenda (FNDE PNAE) descartava linhas ilegíveis e o total ficava menor sem erro | Alta | Confirmado: mês em maiúsculas ou data inválida sumia em silêncio | `ordens_fnde()` estrita: linha que não se lê derruba a coleta. Aplicado também ao PNATE (P5) | `test_pnae_recusa_linha_ilegivel` | Corrigido |
| C3 | Ambos (C3, L3) | `soma_valor` e `/api/resumo` somavam empenhado, liquidado, pago e anulação | Alta | Confirmado em produção e na cópia local | `motivo_sem_soma()`: sem fonte não soma; `tce_despesas` só soma com `evento` ou `agrupar=evento`; licitações e itens não somam. `soma_valor` nulo com `soma_aviso` | `test_etapas_da_despesa_nao_se_somam`, `test_json_das_somas` | Corrigido |
| C4 | Ambos (C4, L2) | A verificação não conferia o estado atual (`registros`) com o histórico | Crítica | Confirmado: mudar `registros.valor` ou o ponteiro passava na verificação | `verificar_estado()` refaz cada item pelos eventos e confere ponteiro, encadeamento, removido e colunas; `limite` explica o que a cadeia não prova; `/api/auditoria/selo` para âncora externa | `TestAuditoriaDoEstado` (4) | Corrigido; âncora externa TODO |
| C5 | Codex (+L9 em parte) | `/api/compras` juntava órgãos no "pago" e tratava ausente como zero | Alta | Confirmado: Câmara e Caixa de Aposentadoria entravam no pago da Prefeitura; contrato sem valor somava 0 | Pago só da Prefeitura, outros em `pago_tce_outros_orgaos`; somas de valores conhecidos com contagem dos sem valor (nulo quando nenhum é conhecido) | `test_compras_separa_orgaos_e_nao_transforma_ausente_em_zero` | Corrigido |
| C6 | Codex | `valor_min=abc` era ignorado e a consulta voltava tudo | Média | Confirmado | `numero_param()` aceita formato BR e EN; inválido dá 400 | `test_filtro_monetario` | Corrigido |
| C7 | Codex | Carga inicial marcada como feita sem rodar (trava ocupada ou erro) | Média | Confirmado: `coletar` saía 0 com a trava ocupada | Códigos 0/1/2/75; marca da carga só com 0 ou 2; prazo por fonte (`--prazo`, 120 min na rotina) deixa o resto pendente sem contar falha | `TestPrazoECodigos` (3, um só no Linux) | Corrigido |
| C8 | Ambos (C8, L11) | Deploy e vigia viam só o processo, não a resposta do site | Média | Confirmado por leitura | `acervo/checar_site.py`; `instalar.sh` volta a versão se falhar; `servidor.sh` reinicia site travado; `atualizar.sh` cria `.deploy_bloqueado` | `test_checar_site`, `bash -n` | Corrigido |
| C9 | Codex | Paginação e identidade sem conferência independente | Média | Confirmado em parte: PNCP não conferia `totalRegistros`, repetido virava `#2`, painel de obras não conferia `totalRows` | `paginar_pncp()` confere o total; `sem_repetidas()` descarta cópia idêntica e recusa conflito; obras conferem quantidade e largura | `test_duplicidade_e_paginacao`, `test_painel_de_obras_confere_quantidade_e_largura` | Parcial: Câmara (`data-pg`) pendente de verificação |
| L1 | Lead | CPF completo público (site, API, CSV, busca) | Crítica | Confirmado: na cópia local, 3.881 versões com CPF (3.840 em `tce_despesas`) | `acervo/privacidade.py`: coleta grava mascarado; HTML, JSON e CSV mascaram na saída; busca por CPF dá 400; `manutencao --aplicar-busca` limpa o índice | `TestPrivacidade`, `test_paginas_renderizam_sem_cpf`, `test_json_e_csv_sem_cpf`, `test_busca_por_cpf_e_recusada` | Corrigido na saída; histórico com CPF fica (TODO) |
| L2 | Ambos | = C4 | Crítica | ver C4 | ver C4 | ver C4 | Corrigido |
| L3 | Ambos | = C3 | Alta | ver C3 | ver C3 | ver C3 | Corrigido |
| L4 | Lead | `pncp_itens` guardava só o primeiro resultado (R$ 7.891 a menos em 2024) | Alta | Confirmado no código; na cópia local não há itens de 2024 para repetir a conta | Guarda todos os resultados, soma `valorTotalHomologado` (nulo se faltar um), preço unitário só se único, fornecedores juntos; `/api/compras` avisa compras cujos itens não fecham com o homologado | `test_itens_pncp_somam_todos_os_resultados`, `test_itens_que_nao_fecham_com_a_licitacao` | Corrigido; recoleta manual necessária |
| L5 | Ambos | = C1 (gravação antes da recusa) | Alta | ver C1 | ver C1 | `test_periodo_recusado_nao_grava_nem_alteracoes_nem_novos` | Corrigido |
| L6 | Ambos | = C1 (fontes pequenas) | Alta | ver C1 | ver C1 | `test_fonte_pequena_tambem_e_protegida`, `test_campo_perdido_em_fonte_pequena` | Corrigido |
| L7 | Lead | Chave do TCE inclui valor e data; correção vira remoção e item novo | Média | Confirmado; a origem não traz id de linha estável | `relacionados` em `/registro/<id>` e na API mostra os outros eventos do mesmo empenho; `manutencao` conta linhagens | `test_correcao_do_tce_fica_ligada_ao_item_antigo`, diagnóstico `tce_linhagem` | Parcial; troca de chave no TODO |
| L8 | Lead | Aditivo contado no ano do contrato | Média | Confirmado: ids 89414 e 89415 na cópia local (= #252454 e #252455 em produção) | Aditivo conta pelo ano da data do termo | `test_aditivo_conta_no_ano_do_termo` | Corrigido |
| L9 | Lead | Emenda sem valor somada como zero em `temas.py` | Média | Confirmado | `total_pago` nulo se faltar valor, com `total_conhecido`, `registros_sem_valor` e `total_parcial`; site mostra "pelo menos" | `test_emenda_sem_valor_nao_vira_zero` | Corrigido |
| L10 | Lead | `href` aceitava `javascript:` | Média | Confirmado no renderizador | `url_segura()` só aceita http e https; CSP sem script | `test_url_segura`, `test_paginas_renderizam_sem_cpf` | Corrigido |
| L11 | Ambos | = C8 | Média | ver C8 | ver C8 | ver C8 | Corrigido |
| L12 | Lead | Endpoints caros sem limite | Média | Confirmado por leitura | Semáforo de 8 pedidos (503 após 15 s), consulta cortada em 30 s, auditoria guardada por 10 min, uma por vez e sem fila (quem chega durante o cálculo leva o último resultado com `em_andamento` ou 503), limites de busca e página | `test_servidor_ocupado_responde_503`, `test_auditoria_cache_e_selo`, `test_datas_e_curingas` | Corrigido; limite por IP no Cloudflare (TODO) |
| L13 | Lead | Vigência de um dia chamada de zero dias | Baixa | Confirmado | Alerta só quando o fim é antes do início (`vigencia_invertida`) | `test_vigencia_invertida_alerta_e_um_dia_nao` | Corrigido |
| L14 | Lead | Concursos sem data recebiam 1º de janeiro | Baixa | Confirmado (0 casos na cópia local) | Data nula quando não há data válida | `test_datas_nao_sao_inventadas` | Corrigido |
| CM1 | Codex | "Quanto foi pago, a quem e por qual órgão" | Melhoria | Útil e barato | Exemplos em `/sobre` e no `llms.txt` com `evento=Valor Pago` e `agrupar=orgao`; o JSON já responde | `test_resumo_por_fornecedor_e_por_evento` | Parcial; bloco no site no TODO |
| CM2 | Codex | Comparar janeiro até o último mês comum | Melhoria | Já existia: `comparacao_nominal` usa a interseção de meses e devolve `meses_comuns` | Nenhuma | Testes já existentes do painel | Já resolvido |
| CM3 | Codex | Geração solar distribuída (ANEEL) | Melhoria | Fonte nova, precisa validar o recurso | Nenhuma | — | TODO |
| S1 | Lead | Dinheiro estadual (emendas e convênios SP) | Melhoria | Fonte nova | Nenhuma | — | TODO |
| S2 | Lead | Trilha da compra ao pagamento | Melhoria | PNCP e TCE não têm chave comum | `relacionados` cobre só o mesmo empenho | — | TODO |
| S3 | Lead | Reconciliação anual TCE × DCA × PNCP | Melhoria | Parte barata implementada | Alerta de itens × homologado; pago da Prefeitura separado | `test_itens_que_nao_fecham_com_a_licitacao` | Parcial |
| S4 | Lead | Exportação completa e citação estável | Melhoria | Citação barata; exportação completa exige streaming | `citacao` na API e "Como citar" na página do registro | `test_json_das_somas` | Parcial |
| S5 | Lead | Resumo em linguagem comum por ano | Melhoria | Exige redação e desenho de página | Nenhuma | — | TODO |
| P1 | Descoberta própria | CPF colado a vírgula (CSV) não era mascarado | Crítica | Reproduzido no teste de ponta a ponta | Bordas do regex trocadas; CSV mascarado campo a campo | `test_mascaramento`, `test_json_e_csv_sem_cpf` | Corrigido |
| P2 | Descoberta própria | Datas `DD/MM/AAAA` ou parciais comparadas como texto; `%` e `_` da busca viravam curinga | Média | Reproduzido | `data_param()` aceita AAAA, AAAA-MM, AAAA-MM-DD e DD/MM/AAAA, o resto dá 400; `LIKE ... ESCAPE` | `test_datas_e_curingas` | Corrigido |
| P3 | Descoberta própria | Câmara (proposições) e `pncp_itens` inventavam data quando faltava | Média | Na cópia local: 1 proposição em 1º/jan e 46 itens no dia 1 | Data nula; ano vem do escopo | `test_datas_nao_sao_inventadas` | Corrigido |
| P4 | Descoberta própria | Item repetido do PNCP virava `#2` e somava em dobro | Alta | Reproduzido | `sem_repetidas()` em contratos, licitações, atas, aditivos e itens | `test_duplicidade_e_paginacao` | Corrigido |
| P5 | Descoberta própria | FNDE PNATE com a mesma perda silenciosa do C2 | Alta | Mesmo código de leitura | Usa `ordens_fnde()` | `test_pnae_recusa_linha_ilegivel` (mesma função) | Corrigido |
| P6 | Descoberta própria | Falha ao buscar resultado de item do PNCP virava item sem fornecedor | Média | Por leitura | `resultado_indisponivel` marcado e contado em `/api/compras` | `test_itens_pncp_somam_todos_os_resultados` | Corrigido |
| P7 | Descoberta própria | `mds_equipamentos` grava a data do ano corrente | Baixa | Por leitura | Nenhuma | — | TODO |
| P8 | Descoberta própria | Busca geral sem `fonte` somava fontes diferentes | Alta | Reproduzido (variante do C3) | Sem fonte não soma | `test_etapas_da_despesa_nao_se_somam` | Corrigido |
| P9 | Descoberta própria | Câmara: cópia exata da mesma linha virava `#2` | Média | Por leitura | `_sem_copias()` antes de numerar repetidos | `test_duplicidade_e_paginacao` | Corrigido |

## Evidências

- **Estado inicial:** `git status` limpo, só com as revisões fora do Git; HEAD `c847ee0`, o mesmo das revisões; 84 testes OK.
- **Diagnóstico só de leitura na cópia local do banco** (`dados/acervo.db`; não é o de produção: 68 execuções e
  242.732 registros), feito com `python -m acervo.manutencao`:
  - cadeia e estado: 0 problemas (`verificar_estado` em 10,8 s);
  - CPF nas versões atuais: `tce_despesas` 3.840, `prefeitura_diario` 21, `itai_diario` 16, `pncp_contratos` 2,
    `pncp_itens` 2. Amostras conferidas: são CPFs reais, em carimbos de assinatura digital e em nomes de MEI;
  - remoções suspeitas: 0 (nenhuma remoção na história local);
  - aditivos em escopo de outro ano: 2 (ids 89414 e 89415, os mesmos que o Lead viu em produção);
  - itens do PNCP no formato antigo com resultado: 499.
- **Site rodando sobre uma cópia do banco** (porta 8471, já desligado): todas as páginas e APIs deram 200, sem CPF
  válido em nenhuma saída. `/api/painel` 2025 com os mesmos totais oficiais; `/api/compras` 2024 com
  `valor_homologado` 24.310.571,31; aditivos de 2026: 10, somando 1.228.350,81 (o valor esperado pelo Lead), e 0 em
  2025; `/api/registros?fonte=tce_despesas&evento=Valor+Pago&desde=2025-01-01&ate=2025-12-31` soma 172.375.791,27; `/api/resumo` sem
  evento devolve total nulo com aviso. Respostas em até 2,8 s; `/api/auditoria/verificar` em 4,8 s na primeira vez e
  imediata depois (guardada). Na cópia, a auditoria só acusou 472 brutos ausentes, porque os brutos não foram
  copiados. `checar_site` contra a cópia: ok.

## Correções por área

1. **Integridade dos números:** regras de soma (C3, L3, P8), ausente não é zero (C5, L9), órgãos separados (C5),
   aditivos pelo ano do termo (L8), itens com todos os resultados (L4), sem datas inventadas (L14, P3).
2. **Coleta incompleta:** conferência antes de gravar e proteção proporcional (C1, L5, L6), leitura estrita do FNDE
   (C2, P5), total do PNCP, repetidos e largura das obras (C9, P4, P9). `--forcar` passa a pular a conferência toda,
   então uma remoção legítima pode ser confirmada.
3. **Auditoria:** `verificar_estado` (C4, L2), selo para âncora externa, texto de limite na resposta.
4. **Privacidade e segurança:** CPF mascarado na coleta, na saída e na busca (L1, P1); `url_segura` e CSP (L10);
   `nosniff`, `Referrer-Policy`, `frame-ancestors 'none'`.
5. **Operação:** códigos de saída e prazo (C7), checagem real do site no deploy e no vigia (C8, L11), marca de deploy
   bloqueado, limites de concorrência e tempo (L12).
6. **API e site:** filtros inválidos dão 400 (C6, P2), `soma_aviso`, `valores_ausentes`, `soma_parcial`,
   `relacionados`, `citacao`, avisos nas páginas de compras e temas, `metodo` atualizado.

## Arquivos

Alterados: `acervo/banco.py`, `acervo/coletar.py`, `acervo/compras.py`, `acervo/fontes.py`, `acervo/fontes_extra.py`,
`acervo/novas_fontes.py`, `acervo/servidor.py`, `acervo/taquarituba_fontes.py`, `acervo/temas.py`, `atualizar.sh`,
`instalar.sh`, `servidor.sh`, `test_novas_fontes.py`, `README.md`, `TODO.md`.

Novos: `acervo/privacidade.py`, `acervo/manutencao.py`, `acervo/checar_site.py`, `test_reviews.py`, este arquivo.

`test_novas_fontes.py` mudou em dois pontos: o registro do TCE do teste ganhou o órgão Prefeitura (o pago agora filtra
por órgão), e o contrato de um dia agora espera nenhum alerta (era o defeito L13).

## Testes

- Antes: 84 OK. Depois: 128 OK, 1 pulado (`test_trava_ocupada_sai_com_75`, que usa `fcntl` e só roda no Linux).
- `test_reviews.py` tem 44 testes: coleta incompleta, prazo e códigos de saída, auditoria do estado, somas e filtros,
  privacidade, fontes, painéis e o site de ponta a ponta (servidor HTTP real num banco temporário, com o CPF fictício
  válido `529.982.247-25`).
- Cenários pedidos e onde estão: coleta vazia e truncada, perda de 50% exatos, conjuntos pequenos e mudança de formato
  (`TestColetaIncompleta`); repetidos e paginação (`test_duplicidade_e_paginacao`, `test_painel_de_obras...`); valor
  ausente e negativo (`test_valor_ausente_nao_vira_zero...`, `test_compras_separa_orgaos...`); comparação de período
  incompleto (testes do painel já existentes, CM2); estado atual × histórico (`TestAuditoriaDoEstado`); banco antigo
  (itens no formato antigo em `test_itens_pncp_somam_todos_os_resultados`, e a cópia do banco real); concorrência
  (`test_servidor_ocupado_responde_503`, trava); falhas de operação (`TestPrazoECodigos`, `test_checar_site`); JSON,
  páginas e gráficos (`TestSiteDePontaAPonta`); CPF (`TestPrivacidade`); coletores (suíte antiga inteira passando).
- Nenhum teste toca o banco real: todos usam pasta temporária ou memória.

## Achados recusados

Nenhum achado foi considerado falso positivo. Três correções propostas foram limitadas de propósito:

- **Apagar CPF das versões antigas e dos brutos (L1):** apagar ou reescrever versões seladas quebra a cadeia que prova
  que o histórico não foi editado. O caminho certo é um mecanismo de redação registrado e selado (TODO, prioridade
  média). Até lá, nenhuma saída pública mostra o CPF.
- **Trocar a chave do TCE (L7):** a origem não tem id de linha estável, e mudar a chave reescreveria todo o histórico.
  Entrou a ligação entre eventos do mesmo empenho.
- **Limite por IP no servidor (L12):** atrás do Cloudflare Tunnel o IP visto é o do túnel. O limite por IP deve ser
  regra do Cloudflare (TODO).

## Melhorias opcionais

Implementadas: CM1 (exemplos e resumo por órgão), S3 parcial (alerta de itens × homologado, pago só da Prefeitura),
S4 parcial (citação). CM2 já existia. Ficaram no `TODO.md`, com prioridade e justificativa: CM3, S1, S2, o resto de
S3 e S4, e S5.

## Pendências e riscos que ficam

- O histórico (versões e brutos) ainda tem CPF. A saída pública mascara, mas quem tiver o arquivo do banco vê.
- Sem âncora externa do selo, quem controla o servidor pode recalcular a cadeia inteira.
- Período novo, sem nada guardado para comparar, não tem como ser conferido.
- A proteção de 50% pode recusar uma limpeza legítima grande da origem. Nesse caso a coleta fica `alerta` e precisa de
  `--forcar` depois de olhar o bruto. É de propósito: coleta ruim não substitui coleta boa.
- Paginação da Câmara (`data-pg`) não conferida contra a origem.
- O mascaramento trata "CPF,5" em texto livre como número decimal. É raro e foi aceito para não estragar valores.

## Impacto nos dados históricos

- Nenhum dado guardado precisa de correção para os totais do painel: eles não mudam.
- `pncp_itens` antigos têm só o primeiro resultado. A correção vem de recoletar (gera versões novas, o histórico
  antigo fica). Enquanto isso, `/api/compras` avisa quais compras não fecham.
- Aditivos e emendas são recalculados na leitura, sem mexer no banco.
- O índice `registros.busca` tem CPF em 3.881 linhas na cópia local. Ele não entra nos selos e pode ser regravado com
  `--aplicar-busca`.

## Atualização segura em produção

1. Commit e `git push` (depois da sua autorização). O servidor puxa sozinho em até 5 minutos e roda `instalar.sh`, que
   agora só considera o deploy bom se `checar_site` passar.
2. Antes, ou logo depois, copie o banco:
   `cp ~/transparencia/dados/acervo.db ~/acervo-antes-reviews.db` (com o site parado ou usando
   `sqlite3 ... ".backup"`).
3. Diagnóstico só de leitura: `cd ~/transparencia && python3 -m acervo.manutencao`.
4. Opcional, depois da cópia: `python3 -m acervo.manutencao --aplicar-busca` (só regrava o índice de busca).
5. Recoleta dos itens: `~/transparencia/coletar.sh --fontes pncp_itens --desde 2023` (pode levar tempo; roda com a
   proteção normal).
6. Guarde o resultado de `https://psoltaquarituba.com.br/transparencia/api/auditoria/selo` fora do servidor.

## Volta atrás

- Código: `git revert` do commit e push; o `atualizar.sh` instala a versão anterior. O esquema do banco não mudou,
  então o código antigo abre o banco normalmente.
- Dados: só o passo 4 altera o banco. Para desfazer, restaure a cópia do passo 2. A recoleta do passo 5 só acrescenta
  versões e eventos selados, como qualquer coleta.
- Se `instalar.sh` falhar, ele mesmo volta para a versão anterior e não tenta de novo aquele commit.

## Conferência depois do deploy

- [ ] `tail ~/transparencia/dados/logs/deploy.log` sem erro e sem `dados/.deploy_bloqueado`.
- [ ] `/api/auditoria/verificar` com `ok: true` e `registros_conferidos` igual ao total de registros.
- [ ] `/api/painel?ano=2025`: receita 196.012.198,39 e pago 172.375.791,27.
- [ ] `/api/registros?fonte=tce_despesas&desde=2025-01-01&ate=2025-12-31`: `soma_valor` nulo com `soma_aviso`; com `evento=Valor Pago`, soma igual ao pago do painel.
- [ ] `/api/compras?ano=2026`: 10 aditivos somando 1.228.350,81; em 2025, zero aditivos.
- [ ] `/api/registros/261098` (e outros que o Lead listou): CPF mascarado; `/busca?q=<CPF>` dá 400.
- [ ] Depois da recoleta: `/api/compras?ano=2024` com itens somando 24.310.571,31 e sem compras que não fecham.
- [ ] Próxima coleta do cron (`coleta.log`) sai com código 0 ou 2, sem `alerta` inesperado.
