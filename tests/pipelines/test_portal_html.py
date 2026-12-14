"""Confere o HTML gerado pelo Zensical: o modo estrito não pega diretiva de inclusão sobrando como texto.

No CI (portal.yml) a variável PORTAL_SITE aponta para o site já construído e o teste é obrigatório,
inclusive a comparação das datas, que falha (em vez de ser pulada) se o clone for raso.
Localmente, sem PORTAL_SITE, o teste constrói o portal se o `zensical` estiver instalado e, senão, é pulado.
"""
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from workflows import RAIZ

sys.path.insert(0, str(RAIZ / "scripts"))
import gerar_paginas_cenarios  # noqa: E402

DIRETIVAS = re.compile(r"\{%|%\}|--8<--|include-markdown")
CENARIOS = sorted(p.name.split("-")[0] for p in (RAIZ / "cenarios").iterdir() if p.is_dir() and p.name[:2].isdigit())


@pytest.fixture(scope="module")
def site(tmp_path_factory) -> Path:
    pronto = os.environ.get("PORTAL_SITE")
    if pronto:
        pasta = Path(pronto)
        assert pasta.is_dir(), f"PORTAL_SITE não existe: {pronto}"
        return pasta
    if not shutil.which("zensical"):
        pytest.skip("zensical não instalado e PORTAL_SITE não definido")
    gerar_paginas_cenarios.gerar()
    subprocess.run(["zensical", "build", "--strict"], cwd=RAIZ, check=True, capture_output=True)
    return RAIZ / "site"


def test_nenhuma_pagina_deixa_diretiva_de_inclusao_como_texto(site: Path):
    sobras = [
        f"{pagina.relative_to(site)}: {DIRETIVAS.search(texto).group(0)}"
        for pagina in site.rglob("*.html")
        if DIRETIVAS.search(texto := pagina.read_text(encoding="utf-8"))
    ]
    assert not sobras, f"diretiva de inclusão sobrou como texto no HTML: {sobras}"


@pytest.mark.parametrize("numero", CENARIOS)
def test_pagina_de_cenario_tem_conteudo_e_ficha(site: Path, numero: str):
    html = (site / "cenarios" / numero / "index.html").read_text(encoding="utf-8")
    assert 'class="ficha-pratica"' in html
    assert "Problema que a prática resolve" in html
    assert "Fase de adoção e fontes" in html


DATA = re.compile(r"(\d{1,2} de [a-zç]+ de \d{4})</span>\s*</span>\s*</aside>")


def _paginas_de_conteudo(site: Path) -> list[Path]:
    return [p for p in site.rglob("index.html")]


def test_toda_pagina_tem_ultima_atualizacao(site: Path):
    sem_data = [str(p.relative_to(site)) for p in _paginas_de_conteudo(site) if not DATA.search(p.read_text(encoding="utf-8"))]
    assert not sem_data, f"páginas sem a data de última atualização: {sem_data}"


@pytest.mark.parametrize("readme", sorted((RAIZ / "cenarios").glob("*/README.md")), ids=lambda p: p.parent.name)
def test_data_do_cenario_e_a_do_ultimo_commit_do_readme(site: Path, readme: Path):
    historico = subprocess.run(
        ["git", "rev-parse", "--is-shallow-repository"], cwd=RAIZ, capture_output=True, text=True
    ).stdout.strip()
    if historico != "false":
        if os.environ.get("PORTAL_SITE"):
            pytest.fail("histórico do git incompleto: o job build do Portal precisa de fetch-depth: 0")
        pytest.skip("histórico do git incompleto ou ausente")
    esperado = gerar_paginas_cenarios.data_do_ultimo_commit(RAIZ, readme)
    numero = readme.parent.name.split("-")[0]
    html = (site / "cenarios" / numero / "index.html").read_text(encoding="utf-8")
    assert DATA.search(html).group(1) == esperado
