# Quadros-síntese das páginas conceituais

Os quadros-síntese deste diretório são os infográficos que sintetizam o conceito central de cada página conceitual em uma imagem de leitura rápida. Eles não substituem o texto alternativo nem as figuras de mecanismo, porque as definições e as consequências de cada prática ficam no conteúdo em Markdown.

## Formato

Cada quadro-síntese é um arquivo SVG desenhado à mão, com tela de 1672 por 941 pontos na proporção 16:9 e fundo `#F7FBFC`. O título fica em caixa alta e o subtítulo descreve o conteúdo em uma frase. Os painéis usam o azul-marinho `#16243A` e o ciano escuro `#2A8A9B`, com o cobalto `#254DB8`, o ciano claro `#5FC0D1` e o âmbar `#F2B84B` nos realces. Os ícones são formados por figuras geométricas simples. O formato vetorial mantém o texto nítido em qualquer largura de tela e permite corrigir um rótulo editando o próprio arquivo.

## Arquivos e páginas

| Arquivo | Página | Conteúdo |
| --- | --- | --- |
| `quadro-sintese-visao-geral.svg` | `index.md` | Aplicação de exemplo com API e interface web no centro de um arco com as seis fases da trilha e os cenários de cada fase. |
| `quadro-sintese-tres-referencias.svg` | `modelos-de-referencia.md` | Três pilares com os rótulos DORA, OWASP DSOMM e SLSA sustentando a faixa da trilha de adoção. |
| `quadro-sintese-fases-trilha.svg` | `trilha.md` | Escada de seis degraus com os cenários de cada fase e a linha do fim da primeira etapa entre o quarto e o quinto degrau. |
| `quadro-sintese-anatomia-workflow.svg` | `github-actions.md` | Evento, workflow `00-repositorio.yml` com os jobs `pytest` e `yamllint`, runners, a action `actions/setup-python` e o resultado no pull request. |
| `quadro-sintese-autoavaliacao.svg` | `autoavaliacao.md` | Prancheta com as seis fases, as quatro primeiras marcadas, ao lado do histórico de execuções da esteira. |

Cada quadro-síntese entra logo abaixo do primeiro parágrafo da página indicada, como Figura 1, com texto alternativo e legenda no formato das demais figuras. A conferência visual é feita com `rsvg-convert -w 1672` e a leitura do PNG gerado.
