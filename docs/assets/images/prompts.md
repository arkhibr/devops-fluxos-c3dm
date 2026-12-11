# Prompts dos infográficos

Os infográficos deste diretório apoiam a leitura das páginas conceituais do portal. Eles não substituem o texto alternativo nem as figuras SVG, porque as definições e as consequências de cada prática ficam no conteúdo em Markdown.

## Prompt-base

> Infográfico acadêmico editorial, proporção 16:9, fundo claro, azul-marinho `#16243A`, cobalto `#254DB8`, ciano `#5FC0D1` e âmbar `#F2B84B`, texto curto em português brasileiro, hierarquia legível, sem logotipos comerciais, sem aparência fotográfica.

## Variações por arquivo

| Arquivo | Página | Complemento do prompt |
| --- | --- | --- |
| `inf-visao-geral.png` | `index.md` | Uma aplicação de exemplo com API e interface web no centro, cercada por seis etapas numeradas em arco que representam as fases de adoção: controle de versão, integração e testes, segurança, artefato e ambientes, liberação progressiva e medição. Rótulos curtos com o nome de cada fase. |
| `inf-tres-referencias.png` | `modelos-de-referencia.md` | Três pilares lado a lado com os rótulos "DORA: capacidades de entrega", "DSOMM: atividades de segurança" e "SLSA: proveniência do artefato", sustentando uma faixa horizontal com o rótulo "Trilha de adoção". |
| `inf-fases-trilha.png` | `trilha.md` | Escada de seis degraus com os rótulos das fases, uma linha tracejada entre o quarto e o quinto degrau com o rótulo "fim da primeira etapa" e uma pequena equipe subindo os quatro primeiros degraus. |
| `inf-anatomia-workflow.png` | `github-actions.md` | Cartão "Evento" ligado por seta a um painel "Workflow" com dois cartões "Job" lado a lado, cada um com três "Steps" empilhados sobre um ícone de servidor rotulado "Runner". Um step aponta para um cartão âmbar "Action". À direita, um cartão "Resultado" com selo de verificação aprovada. |
| `inf-autoavaliacao.png` | `autoavaliacao.md` | Prancheta com seis linhas de verificação numeradas, as quatro primeiras marcadas, ao lado de uma tela que mostra um histórico de execuções da esteira como evidência. Rótulo curto "evidência mostrada na tela". |

## Situação da geração

Os arquivos da tabela ainda não foram gerados. A geração depende da chave da API da xAI no Keychain, no serviço `xai-api-key`, que o lançador do servidor de imagens lê ao iniciar. Depois de gerado, cada infográfico entra logo abaixo do primeiro parágrafo da página indicada, com texto alternativo e legenda no formato das demais figuras.
