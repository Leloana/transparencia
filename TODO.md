# Checklist de dados municipais

[Taquarituba](#taquarituba) · [Itaí](#itaí) · [Fartura](#fartura) · [Taguaí](#taguaí) · [Cobertura do banco](#cobertura-do-banco) · [Próximas pesquisas](#próximas-pesquisas)

Levantamento de fontes em 16/12/2026. O universo de dados públicos é aberto. Este inventário cobre o banco local, os arquivos de pesquisa disponíveis e novas fontes identificadas.

- [x] Encontrado no lugar indicado. **Banco** significa registro ativo, **arquivo** significa pesquisa local e **fonte** significa publicação ou catálogo localizado.
- [ ] Ação pendente ou série ausente do banco. Ausência de registro não significa valor zero nem inexistência do serviço.

## Grupo regional

Taquarituba é a referência para Itaí, Fartura e Taguaí. Os demais municípios ficam apenas no histórico.

- [x] Consultas de Fartura e Taguaí revalidadas em 16/12/2026, com o DATASUS respondendo: Fartura tem 42 meses desde 2023-04 e Taguaí 54 meses até 2026-06. Os meses que faltam seguem sem dado, não como zero.

## Ordem sugerida

1. Integrar os arquivos existentes e validar o PNCP. Priorizar alterações de contratos, emendas, orçamento previsto e pagamentos.
2. Automatizar os diários oficiais de Taquarituba e Itaí. Ligar nomeações, licitações e aditivos aos atos originais por número e data.
3. Completar a comparação regional. Buscar os mesmos dados de folha, compras, saúde e educação para os vizinhos.
4. Medir acesso a serviços. Priorizar filas, vagas, profissionais, água e resíduos, sempre com período e denominador explícitos.

## Cobertura do banco

Cada município tem uma lista própria. O comando `python -m acervo.inventario` atualiza apenas o trecho delimitado abaixo. As caixas desse trecho indicam ao menos uma competência com dado ativo. Para grupos de indicadores, exige-se uma competência em comum. O total de registros inclui outras rubricas e subtotais. Não use a quantidade de registros como medida de desempenho.

<!-- cobertura:inicio -->

Posição do banco local até a execução 45. As datas são competências encontradas, não datas de coleta.

### Taquarituba · IBGE 3553807

279.641 registros ativos.

- [x] População do Censo · 2022
- [x] Estimativas populacionais · 2001, 2002, 2003, 2004, 2005, 2006, 2008, 2009, 2011, 2012, 2013, 2014, 2015, 2016, 2017, 2018, 2019, 2020, 2021, 2024, 2025, 2026
- [x] PIB municipal · 2002, 2003, 2004, 2005, 2006, 2007, 2008, 2009, 2010, 2011, 2012, 2013, 2014, 2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023
- [x] Pagamentos anuais da DCA · 2022, 2023, 2024, 2025
- [x] Saúde paga por ano · 2022, 2023, 2024, 2025
- [x] Educação paga por ano · 2022, 2023, 2024, 2025
- [x] Pessoal e encargos por ano · 2022, 2023, 2024, 2025
- [ ] Pagamento na função saneamento
- [x] Transferências correntes da União · 2022, 2023, 2024, 2025
- [x] FPM bruto · 2022, 2023, 2024, 2025
- [x] Transferências correntes do SUS · 2022, 2023, 2024, 2025
- [x] Transferências correntes do FNDE · 2022, 2023, 2024, 2025
- [x] Transferências de capital da União · 2022, 2023
- [x] Despesa com pessoal LRF e dívida (RGF) · 2022, 2023, 2024, 2025, 2026
- [x] Orçamento previsto e executado (RREO) · 2022, 2023, 2024, 2025, 2026
- [x] Arrecadação mensal por rubrica · 70 meses entre 2021-01 e 2026-10
- [x] Eventos de despesa e fornecedores · 70 meses entre 2021-01 e 2026-10
- [x] Licitações e compras diretas do PNCP · 37 meses entre 2022-07 e 2026-12
- [x] Contratos do PNCP · 33 meses entre 2024-02 e 2026-12
- [x] Atas de registro de preços do PNCP · 32 meses entre 2024-03 e 2026-12
- [x] Termos aditivos do PNCP · 7 meses entre 2026-04 e 2026-11
- [x] Itens e preços unitários do PNCP · 36 meses entre 2024-01 e 2026-12
- [x] Diário Oficial Eletrônico · 79 meses entre 2020-06 e 2026-12
- [x] Licitações no portal municipal · 105 meses entre 2018-05 e 2027-01
- [x] Leis, decretos e portarias municipais · 86 meses entre 2019-04 e 2026-12
- [x] Concursos e processos seletivos municipais · 27 meses entre 2014-10 e 2026-08
- [x] Servidores da Câmara Municipal por cargo · 2024, 2025, 2026
- [x] Câmara Municipal · vereadores, pautas e proposições · 2024, 2025, 2026
- [x] Índice de Efetividade da Gestão (IEG-M / TCE-SP) · 11 meses entre 2014-12 e 2024-12
- [x] CadÚnico, Bolsa Família e BPC (MDS) · 2023, 2024, 2025, 2026
- [x] Demografia e alfabetização no Censo 2022 · 2022
- [x] Empresas, emprego e agropecuária (IBGE) · 2022, 2023, 2024
- [x] Emendas parlamentares federais pagas (CGU) · 39 meses entre 2016-11 e 2026-07
- [x] Servidores e vínculos por cargo · 2023-12, 2024-12, 2025-12, 2026-10, 2026-11
- [x] Matrículas em creche · 2022, 2023, 2024, 2025
- [x] Matrículas na pré-escola · 2022, 2023, 2024, 2025
- [x] Matrículas do 1º ao 5º ano municipal · 2022, 2023, 2024, 2025
- [x] Ideb municipal dos anos iniciais · 2023, 2025
- [x] Ideb público dos anos finais · 2023, 2025
- [x] Ideb público do ensino médio · 2023, 2025
- [x] Docentes municipais (infantil/1º-5º) e ensino médio · 2022, 2023, 2024, 2025
- [x] Repasses FNDE para alimentação escolar (PNAE) · 2022, 2023, 2024, 2025, 2026
- [x] Repasses FNDE para transporte escolar (PNATE) · 2022, 2023, 2024, 2025, 2026
- [x] Consultas médicas primárias · 57 meses entre 2022-01 e 2026-09
- [x] Consultas médicas especializadas · 57 meses entre 2022-01 e 2026-09
- [x] Urgência em atenção especializada · 54 meses entre 2022-01 e 2026-09
- [x] Atendimento médico em pronto atendimento · 57 meses entre 2022-01 e 2026-09
- [x] Estabelecimentos de saúde no CNES · 2026
- [x] Esgotamento segundo os moradores do Censo · 2022
- [x] Abastecimento de água no Censo · 2022
- [x] Coleta de lixo no Censo · 2022
- [x] População com rede de esgoto · 2024
- [x] Tratamento do esgoto coletado · 2024
- [x] Despesas de esgoto por m³ e por economia · 2024
- [x] População total com rede de água (SINISA) · 2024
- [x] Perdas de água na distribuição (SINISA) · 2024
- [x] Coleta domiciliar de resíduos (SINISA) · 2024
- [x] Coleta seletiva de resíduos (SINISA) · 2024
- [x] Despesa de manejo de resíduos por habitante (SINISA) · 2024
- [x] Drenagem e manejo de águas pluviais (SINISA) · 2024

### Itaí · IBGE 3521804

4.685 registros ativos.

- [x] População do Censo · 2022
- [x] Estimativas populacionais · 2024, 2025, 2026
- [x] PIB municipal · 2022, 2023
- [x] Pagamentos anuais da DCA · 2022, 2023, 2024, 2025
- [x] Saúde paga por ano · 2022, 2023, 2024, 2025
- [x] Educação paga por ano · 2022, 2023, 2024, 2025
- [x] Pessoal e encargos por ano · 2022, 2023, 2024, 2025
- [ ] Pagamento na função saneamento
- [x] Transferências correntes da União · 2022, 2023, 2024, 2025
- [x] FPM bruto · 2022, 2023, 2024, 2025
- [x] Transferências correntes do SUS · 2022, 2023, 2024, 2025
- [x] Transferências correntes do FNDE · 2022, 2023, 2024, 2025
- [x] Transferências de capital da União · 2022, 2023, 2024, 2025
- [x] Despesa com pessoal LRF e dívida (RGF) · 2022, 2023, 2024, 2025, 2026
- [x] Orçamento previsto e executado (RREO) · 2022, 2023, 2024, 2025, 2026
- [x] Arrecadação mensal por rubrica · 22 meses entre 2025-01 e 2026-10
- [x] Eventos de despesa e fornecedores · 22 meses entre 2025-01 e 2026-10
- [ ] Licitações e compras diretas do PNCP
- [ ] Contratos do PNCP
- [ ] Atas de registro de preços do PNCP
- [ ] Termos aditivos do PNCP
- [ ] Itens e preços unitários do PNCP
- [x] Diário Oficial Eletrônico · 79 meses entre 2019-06 e 2025-12
- [x] Licitações no portal municipal · 90 meses entre 2019-06 e 2026-12
- [ ] Leis, decretos e portarias municipais
- [ ] Concursos e processos seletivos municipais
- [ ] Servidores da Câmara Municipal por cargo
- [ ] Câmara Municipal · vereadores, pautas e proposições
- [x] Índice de Efetividade da Gestão (IEG-M / TCE-SP) · 2022-12, 2023-12, 2024-12
- [x] CadÚnico, Bolsa Família e BPC (MDS) · 2023, 2024, 2025, 2026
- [x] Demografia e alfabetização no Censo 2022 · 2022
- [x] Empresas, emprego e agropecuária (IBGE) · 2022, 2023, 2024
- [x] Emendas parlamentares federais pagas (CGU) · 2022-12, 2023-12, 2024-12, 2025-12, 2026-12
- [ ] Servidores e vínculos por cargo
- [x] Matrículas em creche · 2022, 2023, 2024, 2025
- [x] Matrículas na pré-escola · 2022, 2023, 2024, 2025
- [x] Matrículas do 1º ao 5º ano municipal · 2022, 2023, 2024, 2025
- [x] Ideb municipal dos anos iniciais · 2023, 2025
- [x] Ideb público dos anos finais · 2023, 2025
- [x] Ideb público do ensino médio · 2023, 2025
- [x] Docentes municipais (infantil/1º-5º) e ensino médio · 2022, 2023, 2024, 2025
- [x] Repasses FNDE para alimentação escolar (PNAE) · 2022, 2023, 2024, 2025, 2026
- [x] Repasses FNDE para transporte escolar (PNATE) · 2022, 2023, 2024, 2025, 2026
- [x] Consultas médicas primárias · 46 meses entre 2022-01 e 2026-09
- [ ] Consultas médicas especializadas
- [ ] Urgência em atenção especializada
- [ ] Atendimento médico em pronto atendimento
- [x] Estabelecimentos de saúde no CNES · 2026
- [x] Esgotamento segundo os moradores do Censo · 2022
- [x] Abastecimento de água no Censo · 2022
- [x] Coleta de lixo no Censo · 2022
- [x] População com rede de esgoto · 2024
- [x] Tratamento do esgoto coletado · 2024
- [x] Despesas de esgoto por m³ e por economia · 2024
- [x] População total com rede de água (SINISA) · 2024
- [x] Perdas de água na distribuição (SINISA) · 2024
- [x] Coleta domiciliar de resíduos (SINISA) · 2024
- [x] Coleta seletiva de resíduos (SINISA) · 2024
- [x] Despesa de manejo de resíduos por habitante (SINISA) · 2024
- [x] Drenagem e manejo de águas pluviais (SINISA) · 2024

### Fartura · IBGE 3515400

1.650 registros ativos.

- [x] População do Censo · 2022
- [x] Estimativas populacionais · 2024, 2025, 2026
- [x] PIB municipal · 2022, 2023
- [x] Pagamentos anuais da DCA · 2022, 2023, 2024, 2025
- [x] Saúde paga por ano · 2022, 2023, 2024, 2025
- [x] Educação paga por ano · 2022, 2023, 2024, 2025
- [x] Pessoal e encargos por ano · 2022, 2023, 2024, 2025
- [ ] Pagamento na função saneamento
- [x] Transferências correntes da União · 2022, 2023, 2024, 2025
- [x] FPM bruto · 2022, 2023, 2024, 2025
- [x] Transferências correntes do SUS · 2022, 2023, 2024, 2025
- [x] Transferências correntes do FNDE · 2022, 2023, 2024, 2025
- [x] Transferências de capital da União · 2023, 2024, 2025
- [x] Despesa com pessoal LRF e dívida (RGF) · 2022, 2023, 2024, 2025, 2026
- [x] Orçamento previsto e executado (RREO) · 2022, 2023, 2024, 2025, 2026
- [x] Arrecadação mensal por rubrica · 22 meses entre 2025-01 e 2026-10
- [x] Eventos de despesa e fornecedores · 22 meses entre 2025-01 e 2026-10
- [ ] Licitações e compras diretas do PNCP
- [ ] Contratos do PNCP
- [ ] Atas de registro de preços do PNCP
- [ ] Termos aditivos do PNCP
- [ ] Itens e preços unitários do PNCP
- [ ] Diário Oficial Eletrônico
- [ ] Licitações no portal municipal
- [ ] Leis, decretos e portarias municipais
- [ ] Concursos e processos seletivos municipais
- [ ] Servidores da Câmara Municipal por cargo
- [ ] Câmara Municipal · vereadores, pautas e proposições
- [x] Índice de Efetividade da Gestão (IEG-M / TCE-SP) · 2022-12, 2023-12, 2024-12
- [x] CadÚnico, Bolsa Família e BPC (MDS) · 2023, 2024, 2025, 2026
- [x] Demografia e alfabetização no Censo 2022 · 2022
- [x] Empresas, emprego e agropecuária (IBGE) · 2022, 2023, 2024
- [x] Emendas parlamentares federais pagas (CGU) · 2022-12, 2023-12, 2024-12, 2025-12, 2026-12
- [ ] Servidores e vínculos por cargo
- [x] Matrículas em creche · 2022, 2023, 2024, 2025
- [x] Matrículas na pré-escola · 2022, 2023, 2024, 2025
- [x] Matrículas do 1º ao 5º ano municipal · 2022, 2023, 2024, 2025
- [x] Ideb municipal dos anos iniciais · 2023, 2025
- [x] Ideb público dos anos finais · 2023, 2025
- [x] Ideb público do ensino médio · 2023, 2025
- [x] Docentes municipais (infantil/1º-5º) e ensino médio · 2022, 2023, 2024, 2025
- [x] Repasses FNDE para alimentação escolar (PNAE) · 2022, 2023, 2024, 2025, 2026
- [x] Repasses FNDE para transporte escolar (PNATE) · 2022, 2023, 2024, 2025, 2026
- [x] Consultas médicas primárias · 42 meses entre 2023-04 e 2026-09
- [ ] Consultas médicas especializadas
- [ ] Urgência em atenção especializada
- [ ] Atendimento médico em pronto atendimento
- [x] Estabelecimentos de saúde no CNES · 2026
- [x] Esgotamento segundo os moradores do Censo · 2022
- [x] Abastecimento de água no Censo · 2022
- [x] Coleta de lixo no Censo · 2022
- [x] População com rede de esgoto · 2024
- [x] Tratamento do esgoto coletado · 2024
- [x] Despesas de esgoto por m³ e por economia · 2024
- [x] População total com rede de água (SINISA) · 2024
- [x] Perdas de água na distribuição (SINISA) · 2024
- [x] Coleta domiciliar de resíduos (SINISA) · 2024
- [x] Coleta seletiva de resíduos (SINISA) · 2024
- [x] Despesa de manejo de resíduos por habitante (SINISA) · 2024
- [x] Drenagem e manejo de águas pluviais (SINISA) · 2024

### Taguaí · IBGE 3553005

1.685 registros ativos.

- [x] População do Censo · 2022
- [x] Estimativas populacionais · 2024, 2025, 2026
- [x] PIB municipal · 2022, 2023
- [x] Pagamentos anuais da DCA · 2022, 2023, 2024, 2025
- [x] Saúde paga por ano · 2022, 2023, 2024, 2025
- [x] Educação paga por ano · 2022, 2023, 2024, 2025
- [x] Pessoal e encargos por ano · 2022, 2023, 2024, 2025
- [ ] Pagamento na função saneamento
- [x] Transferências correntes da União · 2022, 2023, 2024, 2025
- [x] FPM bruto · 2022, 2023, 2024, 2025
- [x] Transferências correntes do SUS · 2022, 2023, 2024, 2025
- [x] Transferências correntes do FNDE · 2022, 2023, 2024, 2025
- [x] Transferências de capital da União · 2023, 2024, 2025
- [x] Despesa com pessoal LRF e dívida (RGF) · 2022, 2023, 2024, 2025, 2026
- [x] Orçamento previsto e executado (RREO) · 2022, 2023, 2024, 2025, 2026
- [x] Arrecadação mensal por rubrica · 22 meses entre 2025-01 e 2026-10
- [x] Eventos de despesa e fornecedores · 22 meses entre 2025-01 e 2026-10
- [ ] Licitações e compras diretas do PNCP
- [ ] Contratos do PNCP
- [ ] Atas de registro de preços do PNCP
- [ ] Termos aditivos do PNCP
- [ ] Itens e preços unitários do PNCP
- [ ] Diário Oficial Eletrônico
- [ ] Licitações no portal municipal
- [ ] Leis, decretos e portarias municipais
- [ ] Concursos e processos seletivos municipais
- [ ] Servidores da Câmara Municipal por cargo
- [ ] Câmara Municipal · vereadores, pautas e proposições
- [x] Índice de Efetividade da Gestão (IEG-M / TCE-SP) · 2022-12, 2023-12, 2024-12
- [x] CadÚnico, Bolsa Família e BPC (MDS) · 2023, 2024, 2025, 2026
- [x] Demografia e alfabetização no Censo 2022 · 2022
- [x] Empresas, emprego e agropecuária (IBGE) · 2022, 2023, 2024
- [x] Emendas parlamentares federais pagas (CGU) · 2022-12, 2023-12, 2024-12, 2025-12, 2026-12
- [ ] Servidores e vínculos por cargo
- [x] Matrículas em creche · 2022, 2023, 2024, 2025
- [x] Matrículas na pré-escola · 2022, 2023, 2024, 2025
- [x] Matrículas do 1º ao 5º ano municipal · 2022, 2023, 2024, 2025
- [x] Ideb municipal dos anos iniciais · 2023, 2025
- [x] Ideb público dos anos finais · 2023, 2025
- [x] Ideb público do ensino médio · 2023, 2025
- [x] Docentes municipais (infantil/1º-5º) e ensino médio · 2022, 2023, 2024, 2025
- [x] Repasses FNDE para alimentação escolar (PNAE) · 2022, 2023, 2024, 2025, 2026
- [x] Repasses FNDE para transporte escolar (PNATE) · 2022, 2023, 2024, 2025, 2026
- [x] Consultas médicas primárias · 54 meses entre 2022-01 e 2026-06
- [ ] Consultas médicas especializadas
- [ ] Urgência em atenção especializada
- [ ] Atendimento médico em pronto atendimento
- [x] Estabelecimentos de saúde no CNES · 2026
- [x] Esgotamento segundo os moradores do Censo · 2022
- [x] Abastecimento de água no Censo · 2022
- [x] Coleta de lixo no Censo · 2022
- [x] População com rede de esgoto · 2024
- [x] Tratamento do esgoto coletado · 2024
- [x] Despesas de esgoto por m³ e por economia · 2024
- [x] População total com rede de água (SINISA) · 2024
- [x] Perdas de água na distribuição (SINISA) · 2024
- [x] Coleta domiciliar de resíduos (SINISA) · 2024
- [x] Coleta seletiva de resíduos (SINISA) · 2024
- [x] Despesa de manejo de resíduos por habitante (SINISA) · 2024
- [x] Drenagem e manejo de águas pluviais (SINISA) · 2024

<!-- cobertura:fim -->

## Taquarituba

### Fontes municipais verificadas

- [x] Fonte · [catálogo real da API](https://www.taquarituba.sp.gov.br/api/dados-abertos/modulos) e [documentação](https://www.taquarituba.sp.gov.br/dados-abertos/). Seis módulos retornados na consulta.
- [x] Fonte · legislação com 87 anos listados, concursos com 12, Diário Oficial com 7, licitações e notícias com 9 cada. A consulta de anos não garante que todos os documentos estejam disponíveis.
- [x] Importar edições do [Diário Oficial](https://www.taquarituba.sp.gov.br/diario-oficial-eletronico) via `prefeitura_diario` (`2020–2026` coletados, `79` meses, com extração automática de `processo_ref`, `modalidade_ref`, `contrato_ref` e `ato_ref`). Pendente baixar anexos/retificações em PDF.
- [x] Importar leis, decretos e portarias via `prefeitura_legislacao` (`2020–2026` coletados). Pendente estender anos anteriores a `2020` e ligar alterações/revogações pelo texto integral dos atos.
- [x] Importar editais de concursos e processos seletivos via `prefeitura_concursos` (`2014–2026`, `35` edições). Pendente parsear PDFs de classificação, convocação e posse por cargo e edital.
- [x] Conferir licitações locais contra o PNCP por processo, órgão e ano via `prefeitura_licitacoes` (`2018–2026`), `pncp_itens` (`1.344` itens em `2025–2026`) e `/compras` (`92` processos vinculados em `2025`, `69` em `2026`). Usar notícias como contexto, sem inferir execução de obra.
- [ ] Resolver o módulo de [atas de registro de preços](https://www.taquarituba.sp.gov.br/api/dados-abertos/anos?modulo=ata-de-registro-de-precos), listado sem anos disponíveis no portal municipal (atas vigentes coletadas diretamente do PNCP via `pncp_atas`).
- [x] Localizar emendas federais pagas via `cgu_emendas` (60 lançamentos de 2016 a 2026, R$ 11,20 mi pagos a favorecidos locais). Pendente localizar obras paralisadas/atrasadas (painel TCE-SP não oferece API JSON direta).
- [x] Fonte · [Câmara](https://camarataquarituba.sp.gov.br/), [unidades de saúde](https://taquarituba.sp.gov.br/guia-da-cidade/estabelecimento/94/unidades-de-saude/), [página do SUS](https://taquarituba.sp.gov.br/sus) e [CNES](https://apidadosabertos.saude.gov.br/cnes/estabelecimentos) (`sus_cnes` integrado com 38 estabelecimentos totais e 11 SUS em 2026).
- [x] Coletar vereadores, pautas, projetos, indicações e requerimentos da Câmara via scraper HTML `camara_proposicoes` (`426` itens em `2025–2026`). Pendente votações nominais, pareceres em PDF e histórico anterior a `2025`.
- [ ] Verificar publicação de filas de consultas, exames, cirurgias e creches com posição mensal agregada. Não arquivar identificadores de pacientes ou crianças.
- [x] Completar meses da folha da Prefeitura (`prefeitura_cargos`, `36` meses entre `2023-12` e `2026-11`) e da Câmara (`camara_cargos`, `2024–2026`). Pendente previdência municipal (`Empresa=2` e `Empresa=3` no Fiorilli seguem dando timeout na rede externa) e quadro de vagas autorizadas/vacantes.
- [x] Ampliar as receitas e despesas do [TCE-SP](https://transparencia.tce.sp.gov.br/municipio/taquarituba) (`tce_receitas` e `tce_despesas`) para `2022–2026` (`58` meses contínuos, `12/12` meses comuns comparáveis em `2022–2025`).

### Pesquisa já disponível fora do acervo

Os arquivos abaixo estão no projeto vizinho `../taquarituba-analise/`. Cada caixa marcada indica material localizado. A integração continua pendente até que haja coleta reproduzível, referência à fonte e validação no banco.

- [x] Arquivo · **01-demografia**. Pirâmides etárias, crescimento, fecundidade estimada, nascidos vivos, óbitos por causa, IDHM, escolas, docentes, rendimento e distorção idade-série.
- [x] Arquivo · **02-economia**. Renda, desigualdade, empresas, salários, ocupações, CadÚnico, Bolsa Família, BPC, agricultura familiar, lavouras, pecuária e exportações.
- [x] Arquivo · **03-bairros**. Setores censitários, bairros, habitação popular e proposições da Câmara por território.
- [x] Arquivo · **04-politica**. Eleições, comparecimento, perfil do eleitorado, composição da Câmara, leis, estrutura administrativa e julgamento de contas.
- [x] Arquivo · **05-financas-publicas**. LOA, execução, dívida, investimento, inflação, emendas estaduais e federais, pareceres do TCE, IEGM, merenda, atas, aditivos e preços de alimentos.
- [x] Arquivo · **07-cultura**. Equipamentos, calendário, contratações de eventos, orçamento, legislação e repasses culturais.
- [x] Arquivo · **08-estrategia**. Ensino médio, oferta técnica e superior, coortes de jovens e ocupação por renda.
- [x] Arquivo · **09-mulheres**. Prevenção, atendimentos, notificações de violência, ocorrências policiais e políticas municipais.
- [x] Arquivo · **10-saude-mental**. Gastos e séries agregadas de mortalidade. Evitar detalhamento que identifique indivíduos.
- [x] Código · coletores `pncp_contratos`, `pncp_licitacoes`, `pncp_atas`, `pncp_aditivos`, `ibge_ipca`, `tesouro_fiscal` e `cgu_emendas` integrados no repositório.
- [x] Validar carga local do PNCP e conciliar contratação, ata, contrato, termo aditivo e pagamento TCE-SP em `/compras` e `/api/compras` (com alertas determinísticos da Lei 14.133/2021).
- [ ] Reproduzir os demais levantamentos pendentes de `../taquarituba-analise/` (setores censitários, TSE, Novo CAGED/RAIS, SSP-SP, SIM/SIH/SINASC e Comex Stat) — já integrados em 16/12/2026: `ibge_demografia`, `ibge_economia` (CEMPRE, PAM, PPM), `mds_protecao` (CadÚnico, PBF, BPC, SUAS), `tce_iegm`, `camara_cargos`, `camara_proposicoes`, `prefeitura_concursos`, `fnde_pnate`, `sinisa_drenagem` e `pncp_itens`.

## Auditoria das fontes e descobertas (16/12/2026)

- **Correções aplicadas**: `Atendimentos.limpar` (TabNet) corrigido para ignorar `"-"` em vez de gravar `0`; `Esgoto.limpar` (SIDRA 9397) corrigido para ignorar `"-"` (usado em Taguaí na categoria "sem banheiro") e parametrizado por `self.ibge`; `Regiao.origem` corrigido para `split("-", 2)`.
- **Função 17 (Saneamento) na DCA**: ausente nos 4 municípios (concessão à SABESP; despesas operacionais estão no `sinisa_esgoto`).
- **Lacuna do PIB 2023 por habitante**: o IBGE SIDRA 6579 não publicou estimativa populacional em 2023 (ano pós-Censo 2022), portanto o PIB/hab comparável em `/regiao` aparece completo em 2022.
- **Saúde (`0301010064` × CNES)**: o CNES confirma unidades básicas ativas nos 4 municípios (Taquarituba 7, Itaí 10, Fartura 4, Taguaí 5); lacunas no SIA/SUS decorrem da migração para o e-SUS APS/SISAB (que não possui API REST pública em `apidadosabertos.saude.gov.br`) e de instabilidade/timeout (`WinError 10060`) no TabNet.
- **Novas fontes oficiais integradas**:
  - **SINISA 2025 (ano ref. 2024)**: além de esgoto, integrados água (`sinisa_agua`, `SINISA_Resultados_Ref2024.zip`) e resíduos sólidos (`sinisa_residuos`, `SINISA_RESIDUOS_planilhas_2024.zip`) para os 4 municípios; resta drenagem/águas pluviais (`SINISA_AGUASPLUVIAIS_Informacoes_Indicadores_2025.zip`).
  - **IBGE SIDRA Censo 2022**: tabelas `6803` (abastecimento de água, var. 381) e `6892` (destino do lixo, var. 381) integradas para os 4 municípios via `ibge_domicilios` e `regiao`.
  - **Inep & FNDE**: `inep_escola` expandido com Ensino Médio (`5913`), Ideb público finais (`78192`) e médio (`78197`), além dos IDs-folha de docentes (`77889`, `5925`, `77997`, `5934`) e escolas (`77895`, `5946`, `78053`, `5955`); `fnde_pnae` integrado para 2022–2026 nos 4 municípios.
  - **TCE-SP, IEG-M e Câmara (scrapers + APIs)**: integrados IEG-M (`tce_iegm`: geral `C+`, `i-Fiscal B+`, `i-Educ B`, `i-Saúde B`), folha agregada da Câmara (`camara_cargos`: `2024–2026`), scraper HTML da Câmara (`camara_proposicoes`: `426` registros em `2025–2026`) e `tce_despesas` histórico de Taquarituba `2022–2024` (`126.425` eventos). Obras paralisadas seguem sem JSON aberto direto.
  - **Proteção social, demografia, agropecuária e PNCP unitário**: integrados `mds_protecao` (`838` registros `2022–2026`), `ibge_demografia` (`53` indicadores do Censo 2022), `ibge_economia` (`242` indicadores CEMPRE/PAM/PPM), `prefeitura_concursos` (`35` editais `2014–2026`), `fnde_pnate` (`85` liberações `2022–2026`), `sinisa_drenagem` (`21` indicadores `2024`) e `pncp_itens` (`1.344` itens unitários em `2025–2026`).

- **Revisão de 16/12/2026 (segunda passada)**:
  - **IEG-M**: o coletor lia o mapa da página inicial do painel, que está congelado no exercício 2020. Passou a usar a consulta JSON do próprio painel por exercício (`2014–2024` publicados), para os 4 municípios.
  - **CEMPRE**: a tabela 1685 termina em 2021. A série de `2022–2024` está na tabela 9509 e entra como `cempre_2022_*`, separada por mudança de metodologia do IBGE.
  - **Vizinhos**: `tce_iegm`, `sinisa_drenagem`, `fnde_pnate`, `mds_protecao`, `ibge_demografia` e `ibge_economia` passaram a ser coletados também para Itaí, Fartura e Taguaí pela fonte `regiao` (exercícios de 2022 em diante). Ainda não aparecem na página `/regiao`.
  - **Datas inválidas dos portais municipais** (`0000-00-00`, ano 1019, ano 2202) deixaram de virar data do registro. O valor recusado fica em `data_invalida_na_origem`.
  - **Servidor público**: fonte nova passa a receber carga histórica no deploy (`coletar.sh --novas`). Períodos que falharem ao baixar (ex.: limite de pedidos do PNCP) são repetidos no deploy seguinte (`coletar.sh --pendentes`, até 3 tentativas no total). Os itens do PNCP dependem das licitações já gravadas: depois de recuperar um ano de `pncp_licitacoes`, rodar `./coletar.sh --fontes pncp_itens --desde <ano>`, que refaz de `<ano>` até hoje (a fonte começa em 2023).

## Itaí

- [x] Fonte · [Transparência](https://www.itai.sp.gov.br/portal-da-transparencia), [legislação](https://www.itai.sp.gov.br/legislacao) e [API de dados abertos](https://www.itai.sp.gov.br/api/dados-abertos/modulos).
- [x] Fonte · cinco módulos. Diário Oficial e licitações com oito anos listados cada, concursos com sete, notícias com 14 e atas de abertura só em 2019.
- [x] Arquivo · dados demográficos, vitais, docentes, rendimento, renda, empresas, agricultura, cultura e turismo no projeto vizinho.
- [x] Reaproveitar o coletor de Diário Oficial para Itaí (`itai_diario`, 806 matérias em 2025; API de 2026 retornou vazia em 16/12/2026) e integrar `licitacao` via `itai_licitacoes` (700 licitações de 2022–2026). Pendente integrar `concurso` de Itaí.
- [ ] Extrair repasses do terceiro setor por entidade e objeto. Conferir prestações de contas e vigências.
- [ ] Localizar vínculos por cargo, separar Prefeitura e [CaixaPrevItaí](https://caixaprevitai.sp.gov.br/) e conferir o regime de pessoal.
- [ ] Investigar os meses ausentes das consultas primárias. Não extrapolar o volume de meses parciais.
- [ ] Aplicar a lista regional comum abaixo.

## Fartura

- [x] Fonte · [TCE-SP](https://transparencia.tce.sp.gov.br/municipio/fartura) e bases regionais pelo código IBGE 3515400.
- [ ] Identificar o portal da folha, a Câmara e as publicações do Diário Oficial.
- [ ] Comparar o volume de consultas por mês e verificar a cobertura das unidades.
- [ ] Aplicar a lista regional comum abaixo.

## Taguaí

- [x] Fonte · [TCE-SP](https://transparencia.tce.sp.gov.br/municipio/taguai) e bases regionais pelo código IBGE 3553005.
- [ ] Verificar dados de pessoal, contratações, convênios e publicações municipais.
- [ ] Verificar a cobertura dos registros de saúde e as diferenças de rede escolar.
- [ ] Aplicar a lista regional comum abaixo.

## Lista regional comum

Cada coluna é independente. Uma caixa vazia indica trabalho proposto para aquela cidade. O escopo desta tabela é a integração ao acervo, inclusive quando já existe material em CSV. As fontes de partida estão na seção seguinte.

| Entrega adicional | Itaí | Fartura | Taguaí |
|---|:---:|:---:|:---:|
| PIB nominal e real por habitante | ☑ | ☑ | ☑ |
| Arrecadação, pagamentos, fornecedores e repasses mensais | ☑ | ☑ | ☑ |
| PPA, LDO, LOA, RREO, RGF, dívida e restos a pagar | ☑ | ☑ | ☑ |
| PNCP por CNPJ, aditivos e preços comparáveis | ☐ | ☐ | ☐ |
| Servidores ativos e vínculos por cargo e entidade | ☐ | ☐ | ☐ |
| Consultas especializadas, urgências e pronto atendimento | ☐ | ☐ | ☐ |
| Escolas, docentes, rendimento, vagas e transporte escolar | ☐ | ☐ | ☐ |
| Cobertura de água, resíduos, drenagem e qualidade da água | ☑ | ☑ | ☑ |
| Emprego, renda, benefícios e produção agropecuária | ☐ | ☐ | ☐ |
| Emendas, obras e transferências voluntárias | ☐ | ☐ | ☐ |
| Atos, proposições, votações e execução das leis | ☐ | ☐ | ☐ |
| Ocorrências, população por bairro, trânsito e equipamentos | ☐ | ☐ | ☐ |

> Notas da tabela regional: TCE-SP dos vizinhos entra por resumos mensais agregados (2025 completo via `tce_resumo`), enquanto lançamentos individuais por empenho ficam só em Taquarituba. Em educação já foram integrados Ideb (iniciais, finais e médio), matrículas, docentes/escolas (pesquisa 13) e PNAE (`fnde_pnae`), faltando rendimento/fluxo, vagas em creche e PNATE. Em saneamento já estão integrados SINISA Água, Esgoto e Resíduos (2024) e Censo 2022 (`6803`/`6892`/`9397`), faltando drenagem e Sisagua. Em emendas, `cgu_emendas` está integrado nos 4 municípios, faltando obras paralisadas e convênios do Transferegov.

## Próximas pesquisas

Estas são oportunidades para os quatro municípios. A existência de uma plataforma não garante publicação municipal, série completa ou acesso por API. Primeiro validar a cobertura com os quatro códigos IBGE, o ano e a unidade.

### Orçamento, fiscalização e compras

- [x] [Siconfi](https://apidatalake.tesouro.gov.br/docs/siconfi/) · receita corrente líquida, dívida consolidada, despesa com pessoal por Poder, disponibilidade de caixa, restos a pagar e resultados fiscais (`tesouro_fiscal` integrado para os 4 municípios).
- [x] [TCE-SP](https://www.transparencia.tce.sp.gov.br/conjunto-de-dados) e [IEG-M](https://iegm.tce.sp.gov.br/) · receitas e despesas completas de `2022–2026` para Taquarituba e faixas do IEG-M (`tce_iegm`, exercícios `2014–2024`) para os 4 municípios. Pendentes pareceres completos, julgamentos pela Câmara e alertas de execução.
- [x] [Obras atrasadas ou paralisadas](https://www.tce.sp.gov.br/informacoes-sobre-obras-paralisadas-e-ou-atrasadas) · integradas em 16/12/2026 via `tce_obras` (consulta `obrasTabela` do Painel de Obras) para Taquarituba e, na fonte `regiao`, para os três vizinhos: situação, contratada, órgão, ano e valor do ajuste. Pendente: endereço, motivo da paralisação, medição e prazos, que o painel só mostra na ficha de cada obra e não vieram preenchidos para estes municípios.
- [x] [Portal da Transparência / CGU](https://portaldatransparencia.gov.br/download-de-dados) · emendas federais pagas por autor e favorecido integradas via `cgu_emendas`. Transferências especiais e fundo a fundo integradas em 16/12/2026 via `transferegov` (API aberta, por CNPJ da Prefeitura e código IBGE). Pendente: convênios e contratos de repasse, que a API não oferece e só existem em arquivos nacionais grandes do antigo Siconv.
- [x] [PNCP](https://pncp.gov.br/) · compras, contratos, atas, aditivos e itens unitários (`pncp_itens`, `1.344` itens em `2025–2026`) integrados para Taquarituba. Pendente estender itens para todo o histórico `2024–2025` e plano anual de contratações.
- [ ] Comparar preço por kg, litro ou unidade apenas com especificação e embalagem equivalentes. Medir concentração por fornecedor, participação local e prazos de pagamento.
- [ ] Tributos municipais · IPTU, ITBI, ISS, inadimplência agregada, dívida ativa, isenções, renúncias, parcelamentos e recuperação.
- [ ] Patrimônio · imóveis, locações, cessões, frota, combustível, manutenção e leilões. Separar custo recorrente de aquisição.
- [ ] Previdência · ativos, aposentados, pensionistas, aportes, resultado atuarial, investimentos e repasses patronais.
- [ ] Controle social · pedidos de acesso à informação, tempo de resposta, recursos, manifestações da ouvidoria, audiências e atas de conselhos.

### Saúde, proteção social e educação

- [x] [CNES](https://cnes.datasus.gov.br/) · estabelecimentos de saúde e unidades SUS/UBS/CAPS/hospitais integrados para os 4 municípios (`sus_cnes`). Pendente equipes, leitos e carga horária por competência.
- [ ] [DATASUS](https://datasus.saude.gov.br/informacoes-de-saude-tabnet/) · internações por residência e atendimento, deslocamentos, permanência, partos, causas evitáveis e valores aprovados.
- [ ] Atenção primária · cobertura de equipes, visitas domiciliares, odontologia, vacinação, pré-natal e acompanhamento de hipertensão e diabetes.
- [ ] Vigilância · dengue, arboviroses, doenças respiratórias, nascimentos e mortalidade. Usar taxas por faixa etária e médias móveis para eventos raros.
- [ ] Medicamentos · lista municipal, estoques públicos, faltas, compras, distribuição, vencimentos e preços unitários.
- [ ] Saúde mental · rede de atendimento, acolhimentos, acompanhamento em CAPS e despesas específicas. Evitar publicação de células pequenas.
- [x] [Censo SUAS e Assistência](https://aplicacoes.mds.gov.br/sagi/servicos/misocial) (`mds_protecao`) · equipamentos socioassistenciais (`21` registros), famílias no CadÚnico, Bolsa Família e BPC (`2022–2026`) integrados para Taquarituba. Pendentes atendimentos/equipes mensais internos do SUAS e benefícios eventuais municipais.
- [ ] [Inep](https://www.gov.br/inep/pt-br/acesso-a-informacao/dados-abertos) · Ideb (iniciais, finais e médio), matrículas, docentes e escolas via IBGE já estão em `inep_escola`; pendentes turmas, alunos por professor, jornada integral, infraestrutura e rotatividade docente nos microdados.
- [ ] Aprovação, reprovação, abandono, distorção idade-série, Saeb por disciplina e participação na avaliação. Separar rede, etapa e edição.
- [x] Merenda e transporte do FNDE · PNAE (`fnde_pnae`) e PNATE (`fnde_pnate`) de `2022–2026` integrados para Taquarituba; pendentes rotas, dias letivos e agricultura familiar.
- [ ] Creche · demanda, vagas ofertadas, fila agregada por faixa etária, matrículas e expansão de unidades.

### Território, economia e ambiente

- [x] [IBGE SIDRA](https://sidra.ibge.gov.br/) · domicílios água/lixo/esgoto e demografia Censo 2022 (`ibge_demografia`: urbano/rural, cor/raça, alfabetização, pirâmide etária) integrados para Taquarituba; pendentes setores censitários, renda domiciliar por bairro e deficiência.
- [ ] Setores censitários · mapear bairros, equipamentos, iluminação, calçadas, pavimentação e arborização. Registrar alterações de limites entre censos.
- [ ] Habitação · déficit estimado, regularização fundiária, unidades contratadas e entregues, alvarás de construção e habite-se.
- [x] Empresas e agropecuária (`ibge_economia`: CEMPRE, lavouras PAM e pecuária PPM) integrados para Taquarituba. Pendentes microdados mensais de saldo formal no Novo CAGED/RAIS e MEI.
- [ ] Comércio exterior · valor por produto e destino, diversidade e concentração das exportações.
- [x] [SINISA](https://www.gov.br/cidades/pt-br/acesso-a-informacao/acoes-e-programas/saneamento/sinisa/resultados-sinisa) · módulos água (`sinisa_agua`), esgoto (`sinisa_esgoto`), resíduos (`sinisa_residuos`) e drenagem/águas pluviais (`sinisa_drenagem`) Ref2024 integrados para Taquarituba.
- [ ] [Sisagua](https://dadosabertos.saude.gov.br/dataset/sisagua-controle-mensal-parametros-basicos) · amostras, parâmetros, cobertura e resultados fora do padrão, distinguindo controle e vigilância.
- [ ] Chuva, estiagem, nível de rios, outorgas, enchentes, desastres reconhecidos, gastos emergenciais e áreas de risco.
- [ ] Uso do solo, vegetação nativa, queimadas, recuperação ambiental e áreas protegidas.
- [ ] [ANEEL](https://dadosabertos.aneel.gov.br/pt_BR/dataset/relacao-de-empreendimentos-de-geracao-distribuida) · geração distribuída, quantidade de instalações, potência e fontes de energia.
- [ ] Conectividade · acessos de banda larga, tecnologia, cobertura móvel e conectividade de equipamentos públicos.

### Cidadania, mobilidade e cultura

- [ ] Frota por tipo, linhas e horários de ônibus, tarifa, subsídios, viagens e passageiros. Avaliar acesso aos serviços nas áreas rurais.
- [ ] Sinistros de trânsito · gravidade, via, horário, modo de transporte e série por população ou frota.
- [ ] Segurança pública · ocorrências por tipo, violência doméstica e rede de proteção. Diferenciar notificações, boletins e vítimas.
- [x] [Dados abertos do TSE](https://dadosabertos.tse.jus.br/) · participação, votos agregados, candidaturas, prestação de contas e composição legislativa por eleição. Integrado em 16/12/2026 via `tse_eleicoes`: totalização oficial de 2024 (prefeito e vereador) para Taquarituba e, na fonte `regiao`, para os três vizinhos. Pendente: eleições anteriores, candidaturas, prestação de contas e resultado por seção.
- [ ] Cultura e esporte · equipamentos, editais, projetos, repasses, eventos, público contabilizado, contratos e manutenção.
- [ ] Turismo · meios de hospedagem, prestadores cadastrados, fluxo, calendário regional e gastos de infraestrutura. Separar estimativas de público de contagens verificadas.
- [ ] Transporte intermunicipal, consórcios, rateio de custos e serviços compartilhados. Identificar a população atendida além da residente.

## Banco público e consultas por área (16/12/2026)

Feito: coletor do arquivo anual do TCE com todas as colunas (`tce_despesas_detalhe`), ligação empenho →
licitação pelo histórico, banco público com tabelas ligadas, conciliações e alertas, `/api/gastos`, `/api/sql`,
`/dados` e download do SQLite. Ver a seção "Banco público, gasto por área e SQL" do README. Falta:

### Alta

- [ ] Depois do deploy, o `--novas` traz só 2024 e 2025 de `tce_despesas_detalhe` (o TCE só publica o arquivo
  de um ano depois que ele acaba, e cada ano ocupa uns 175 MB de memória até gravar). Os anos anteriores vêm um por
  vez, cerca de 2 GB de download e 2 minutos cada: `for a in 2023 2022 2021; do ./coletar.sh --fontes tce_despesas_detalhe --escopos $a; done; ./publicar.sh`.
  Depois, conferir no `/dados` que TCE x DCA bate em todos os anos.
- [ ] Recoletar `pncp_itens` (`./coletar.sh --fontes pncp_itens --desde 2023`): sem a situação dos itens, o alerta
  "licitação sem resultado" fica vazio.
- [ ] Rodar `python3 -m acervo.manutencao --aplicar-busca` (depois de copiar o banco) para os itens antigos ganharem
  os números normalizados na busca.

### Média

- [ ] Ver se o `id_despesa_detalhe` é estável entre as coletas semanais. Se for, ele resolve a chave instável do
  `tce_despesas` (L7 das revisões): a API mensal poderia ser ligada a ele, e correções de valor deixariam de virar
  remoção + item novo. Se não for, a conferência recusa a coleta (metade das chaves trocadas) e o log mostra.
- [ ] Diário Oficial com texto integral: hoje o acervo guarda só o resumo de cada matéria que a Prefeitura publica.
  O PDF inteiro precisa de extração de texto (e OCR nas edições escaneadas), o que pede ferramenta fora da
  biblioteca padrão (`pdftotext`, `tesseract`). Caminho: usar `pdftotext` se estiver instalado no servidor e
  guardar o texto como versão nova da matéria.
- [ ] Ligação empenho → contrato: o histórico às vezes cita o contrato ("Contrato nº 12/2024"). Hoje a ligação é só
  com a licitação, e da licitação ao contrato pelo PNCP.
- [ ] Alerta de fornecedor sem contrato: filtrar órgãos públicos (Ministério da Fazenda, INSS, concessionárias) e
  conferir no PNCP de 2021 a 2023, que a cópia local não tem.
- [ ] Conciliação PNATE x subfunção de transporte escolar (12.361 com ação de transporte), como a do PNAE.

### Baixa

- [ ] Parquet por tabela: precisa de biblioteca fora da padrão (pyarrow ou DuckDB). O SQLite já abre direto no
  DuckDB (`ATTACH`), então só vale se alguém pedir.
- [ ] Datasette por cima do banco público. O `/api/sql` e o `/dados` cobrem o essencial sem dependência nova; o
  Datasette pode rodar à parte, apontando para `dados/publico/acervo-publico.sqlite`.
- [ ] Servidor MCP com ferramentas `gasto`, `fornecedor`, `licitacao` e `sql`. Com o SQL público, deixou de ser
  prioridade.
- [ ] Despesa detalhada dos municípios vizinhos (o mesmo zip traz todos): bastaria filtrar mais códigos IBGE.

## Pendências das revisões de 16/12/2026

Vindas de `review-codex.md` e `review-lead.md`. O que foi corrigido e por quê está em `IMPLEMENTACAO-REVIEWS.md`.
Aqui fica só o que não entrou nesta rodada.

### Alta

- [ ] Recoletar `pncp_itens` no servidor: `./coletar.sh --fontes pncp_itens --desde 2023`. Os itens antigos guardaram
  só o primeiro resultado de cada item. Sem isso o alerta de "itens que não fecham" de `/api/compras` mostra a
  diferença antiga (Lead: 7.891 de 24,31 milhões em 2024).
- [ ] Rodar `python3 -m acervo.manutencao` no servidor depois do deploy, copiar o banco e, se aprovado,
  `--aplicar-busca` (tira CPF do índice de pesquisa).
- [ ] Guardar fora do servidor o selo de `/api/auditoria/selo` (por exemplo, um commit semanal num repositório à parte
  ou e-mail). Sem âncora externa, quem tem acesso ao servidor pode recalcular a cadeia inteira.

### Média

- [ ] Redação de dados pessoais no histórico: versões antigas e brutos ainda têm CPF (3.881 versões na cópia local).
  Apagar quebra a cadeia. Caminho proposto: tabela `redacoes` com o hash original, o hash redigido e o motivo,
  selada numa execução própria, e a verificação aceitando a troca. Precisa de desenho e migração com volta.
- [ ] Chave do TCE sem valor e data: hoje `escopo|orgao|empenho|evento|data|valor`, então correção de valor vira item
  novo + remoção. A API já liga os eventos do mesmo empenho (`relacionados`), mas a chave estável depende de a origem
  ter um id de linha. Mudar a chave exige migração de todo o histórico, por isso ficou de fora.
- [ ] Limite por IP no Cloudflare (Rate Limiting Rules) além do semáforo do servidor.
- [ ] Câmara: conferir se a paginação (`data-pg`) do site da Câmara pode cortar proposições sem erro.
- [ ] `mds_equipamentos` grava a data do ano corrente: trocar pela data de referência da origem quando ela existir.

### Melhorias sugeridas pelas revisões (por valor ao morador)

- [ ] Média · Trilha única da compra ao pagamento (Lead S2): uma página por contrato ou fornecedor com licitação,
  contrato, aditivos, itens e empenhos/pagamentos do TCE. Hoje só há `relacionados` dentro do mesmo empenho. Depende
  de casar CNPJ e número de empenho entre PNCP e TCE, que não têm chave comum.
- [ ] Média · Reconciliação anual explícita (Lead S3): TCE pago × DCA × PNCP contratado/homologado lado a lado, com
  diferença e cobertura. Já existe o alerta de itens × homologado em `/api/compras`.
- [ ] Média · Exportação completa (Lead S4): CSV de todos os resultados filtrados, com cabeçalho da coleta (id e selo
  da execução). A citação estável por registro (`citacao` em `/api/registros/<id>` e "Como citar") já entrou.
- [ ] Média · Dinheiro estadual (Lead S1): emendas impositivas e convênios com municípios do Portal de Dados Abertos
  de SP. Fonte nova, seguir os critérios abaixo.
- [ ] Baixa · Resumo em linguagem comum por ano (Lead S5) e "quanto foi pago, a quem e por qual órgão" (Codex 1):
  `/api/resumo?fonte=tce_despesas&evento=Valor Pago&agrupar=orgao` (ou `pessoa`) já responde em JSON; falta o bloco
  no site.
- [ ] Baixa · Geração solar distribuída por município (Codex 3), base da ANEEL. Validar o recurso tabular antes.

## Critérios para concluir cada integração

- [ ] Identificar fonte primária, formato, código municipal, entidade, abrangência, período, unidade e licença ou restrições de acesso.
- [ ] Definir chave estável, atualização, histórico, validação de duplicatas e tratamento de revisões e indisponibilidade.
- [ ] Conferir uma amostra contra a publicação original e repetir a coleta sem duplicar registros.
- [ ] Publicar origem e metodologia na API e no painel. Separar dados ausentes de zero e sinalizar anos incompletos.
- [ ] Comparar períodos, redes e conceitos equivalentes. Exibir denominadores, deflatores e cobertura de cada cidade.
- [ ] Agregar dados pessoais antes de arquivar, evitar identificação indireta e testar a rotina sem intervenção de agente.
