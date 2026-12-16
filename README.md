# Acervo de Transparência de Taquarituba/SP

Rotina 100% por script (sem agentes) que baixa dados de transparência, limpa, guarda com histórico
auditável e serve um site simples (estilo acervo) e uma API JSON para agentes de IA.
Só usa a biblioteca padrão do Python 3, sem `pip install`.

## Fontes

| id | O quê | Origem | Quando coleta |
|---|---|---|---|
| `tce_despesas` | Empenhos, liquidações e pagamentos (Prefeitura, Câmara, previdência) | API do TCE-SP | todo dia 05:40 |
| `tce_receitas` | Receitas arrecadadas por mês | API do TCE-SP | todo dia 05:40 |
| `pncp_contratos` | Contratos da Prefeitura | API do PNCP | a cada 3 horas |
| `pncp_licitacoes` | Licitações e compras diretas | API do PNCP | a cada 3 horas |

Para incluir uma fonte nova, crie uma classe em `acervo/fontes.py` com `escopos_padrao`, `baixar` e `limpar`, e registre em `FONTES`.

## Como o histórico é auditável

- Nada é apagado. Cada versão de um item é guardada pelo SHA-256 do JSON canônico.
- Toda coleta vira uma linha em `execucoes`, com o que entrou, mudou, sumiu ou voltou na origem.
- A resposta bruta de cada fonte fica em `dados/brutos/AAAA/MM/DD/` (gzip), com o SHA-256 anotado.
- Cada coleta tem um selo que inclui o selo da anterior (cadeia). Editar o passado quebra a cadeia.
- Conferir: `python3 -m acervo.coletar --verificar` ou abrir `/api/auditoria/verificar`. O cron confere todo domingo.
- Proteção contra falha da origem: se mais da metade de um mês/ano some de uma vez, a remoção não é aplicada e a coleta fica como `alerta`.

## Site e API

Público em https://transparencia.myall.net.br (Cloudflare Tunnel até a porta 8430 do servidor).

- Site: `/`, `/busca`, `/fonte/<id>`, `/registro/<id>`, `/atualizacoes`, `/sobre`
- API: `/api`, `/api/fontes`, `/api/registros`, `/api/registros/<id>`, `/api/resumo`, `/api/execucoes`, `/api/auditoria/verificar`
- Para agentes: `/llms.txt` explica tudo em texto curto.

## Deploy

O código vive em https://github.com/Leloana/transparencia, e o servidor tem um clone em `~/transparencia`.
O deploy é automático: a cada 5 minutos o servidor roda `atualizar.sh`, que confere o GitHub e,
se houver commit novo, faz `git pull --ff-only` e `instalar.sh`. Basta dar `git push` no PC.

- Se o site não subir com o código novo, ele volta sozinho para a versão anterior e não tenta de novo
  aquele commit: corrija e envie um commit novo.
- Se alguém editou arquivos direto no servidor, ele não apaga nada: para e avisa no log.
- Log: `tail -f ~/transparencia/dados/logs/deploy.log`

Para não esperar os 5 minutos:

```powershell
ssh leloana@192.168.15.200 "~/transparencia/atualizar.sh; tail -5 ~/transparencia/dados/logs/deploy.log"
```

Os dados em `~/transparencia/dados/` ficam fora do Git e não são tocados. Não use `scp` por cima do clone:
mistura o código com o do Windows e deixa o Git do servidor sujo.

## No servidor

```bash
tail -f ~/transparencia/dados/logs/coleta.log      # acompanhar coletas
~/transparencia/coletar.sh --fontes tce_despesas    # coletar agora
cd ~/transparencia && python3 -m acervo.coletar --verificar
```

## Testar no Windows

```powershell
$env:ACERVO_DADOS = "$env:TEMP\acervo"; python -B -m acervo.coletar --fontes pncp_contratos; python -B -m acervo.servidor --host 127.0.0.1
```
