"""Gera as páginas docs/cenarios/NN.md do portal a partir dos README de cada cenário.

O Zensical não tem plugin de inclusão nem hooks em Python. Por isso cada página é o
README do cenário, copiado com a ficha da prática logo abaixo do título. Os links
dos README são escritos a partir de `cenarios/NN-nome/` (`../../docs/trilha.md`);
na cópia, em `docs/cenarios/`, o prefixo vira `../`.

Uso: python scripts/gerar_paginas_cenarios.py   (rode antes de `zensical build`)
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ficha_pratica import inserir_ficha  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent
AVISO = "<!-- Gerado por scripts/gerar_paginas_cenarios.py. Edite cenarios/{pasta}/README.md. -->\n\n"


def gerar(raiz: Path = RAIZ) -> list[Path]:
    destino = raiz / "docs" / "cenarios"
    gerados = []
    for readme in sorted((raiz / "cenarios").glob("*/README.md")):
        pasta = readme.parent.name
        numero = pasta.split("-")[0]
        texto = inserir_ficha(numero, readme.read_text(encoding="utf-8").replace("](../../docs/", "](../"))
        pagina = destino / f"{numero}.md"
        pagina.write_text(AVISO.format(pasta=pasta) + texto, encoding="utf-8")
        gerados.append(pagina)
    return gerados


if __name__ == "__main__":
    print(f"{len(gerar())} páginas de cenário geradas")
