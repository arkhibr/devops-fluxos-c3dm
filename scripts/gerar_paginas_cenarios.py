"""Gera as páginas docs/cenarios/NN.md do portal a partir dos README de cada cenário.

O Zensical não tem plugin de inclusão nem hooks em Python. Por isso cada página é o
README do cenário, copiado com a ficha da prática logo abaixo do título. Os links
dos README são escritos a partir de `cenarios/NN-nome/` (`../../docs/trilha.md`);
na cópia, em `docs/cenarios/`, o prefixo vira `../`.

A data "Última atualização" dessas páginas é a do último commit do README de origem
(o plugin git-revision-date-localized só enxerga a página gerada, sem histórico).
Exige o histórico completo do git (em CI, `fetch-depth: 0`).

Uso: python scripts/gerar_paginas_cenarios.py   (rode antes de `zensical build`)
"""

import os
import subprocess
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ficha_pratica import inserir_ficha  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent
MESES = [
    "janeiro", "fevereiro", "março", "abril", "maio", "junho",
    "julho", "agosto", "setembro", "outubro", "novembro", "dezembro",
]
# Mesmo markup que o tema usa para "Última atualização" (partials/source-file.html).
ULTIMA_ATUALIZACAO = """

<aside class="md-source-file">
  <span class="md-source-file__fact">
    <span class="md-icon" title="Última atualização">
      <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><path d="M21 13.1c-.1 0-.3.1-.4.2l-1 1 2.1 2.1 1-1c.2-.2.2-.6 0-.8l-1.3-1.3c-.1-.1-.2-.2-.4-.2m-1.9 1.8-6.1 6V23h2.1l6.1-6.1zM12.5 7v5.2l4 2.4-1 1L11 13V7zM11 21.9c-5.1-.5-9-4.8-9-9.9C2 6.5 6.5 2 12 2c5.3 0 9.6 4.1 10 9.3-.3-.1-.6-.2-1-.2s-.7.1-1 .2C19.6 7.2 16.2 4 12 4c-4.4 0-8 3.6-8 8 0 4.1 3.1 7.5 7.1 7.9l-.1.2z"/></svg>
    </span>
    <span>{data}</span>
  </span>
</aside>
"""
AVISO = "<!-- Gerado por scripts/gerar_paginas_cenarios.py. Edite cenarios/{pasta}/README.md. -->\n\n"


def git(raiz: Path, *args: str) -> str:
    ambiente = {**os.environ, "TZ": "UTC"}
    return subprocess.run(
        ["git", *args], cwd=raiz, check=True, capture_output=True, text=True, env=ambiente
    ).stdout.strip()


def data_do_ultimo_commit(raiz: Path, arquivo: Path) -> str:
    """Data do último commit que alterou o arquivo, por extenso em pt-BR (ex.: 11 de dezembro de 2026)."""
    if git(raiz, "rev-parse", "--is-shallow-repository") == "true":
        raise SystemExit("histórico do git incompleto: use `fetch-depth: 0` no checkout")
    iso = git(raiz, "log", "-1", "--format=%cd", "--date=format-local:%Y-%m-%d", "--", str(arquivo))
    if not iso:
        raise SystemExit(f"sem commit para {arquivo}: a data de atualização não pode ser calculada")
    dia = date.fromisoformat(iso)
    return f"{dia.day} de {MESES[dia.month - 1]} de {dia.year}"


def gerar(raiz: Path = RAIZ, com_data: bool = True) -> list[Path]:
    """Gera as páginas. Com `com_data=False` não consulta o git (testes de estrutura, que rodam em clone raso)."""
    destino = raiz / "docs" / "cenarios"
    gerados = []
    for readme in sorted((raiz / "cenarios").glob("*/README.md")):
        pasta = readme.parent.name
        numero = pasta.split("-")[0]
        texto = inserir_ficha(numero, readme.read_text(encoding="utf-8").replace("](../../docs/", "](../"))
        pagina = destino / f"{numero}.md"
        rodape = ULTIMA_ATUALIZACAO.replace("{data}", data_do_ultimo_commit(raiz, readme)) if com_data else ""
        pagina.write_text(AVISO.format(pasta=pasta) + texto.rstrip("\n") + rodape, encoding="utf-8")
        gerados.append(pagina)
    return gerados


if __name__ == "__main__":
    print(f"{len(gerar())} páginas de cenário geradas")
