"""Testes do portal MkDocs: cada cenário tem página e entrada no nav, com as seções fixadas."""
import re
from pathlib import Path

import pytest
import yaml

from workflows import RAIZ

SECOES = [
    "## Problema que a prática resolve",
    "## Workflow do cenário",
    "## Como executar",
    "## Como levar a prática a um sistema existente",
    "## Fase de adoção e fontes",
]
READMES = sorted((RAIZ / "cenarios").glob("*/README.md"))


class LeitorMkdocs(yaml.SafeLoader):
    """Loader que ignora tags como `!!python/name:` usadas pelo tema Material."""


LeitorMkdocs.add_multi_constructor("tag:yaml.org,2002:python/", lambda loader, suffix, node: None)
LeitorMkdocs.add_multi_constructor("!", lambda loader, suffix, node: None)


def carregar_mkdocs() -> dict:
    with open(RAIZ / "mkdocs.yml", encoding="utf-8") as arquivo:
        return yaml.load(arquivo, Loader=LeitorMkdocs)


def arquivos_do_nav(item) -> list[str]:
    if isinstance(item, str):
        return [item]
    if isinstance(item, list):
        return [a for sub in item for a in arquivos_do_nav(sub)]
    if isinstance(item, dict):
        return [a for sub in item.values() for a in arquivos_do_nav(sub)]
    return []


def test_mkdocs_tem_configuracao_basica():
    config = carregar_mkdocs()
    assert config["site_name"] == "Fluxos de CI/CD e DevSecOps"
    assert config["theme"]["name"] == "material"
    assert config["theme"]["language"] == "pt-BR"
    assert "superpowers/" in config["exclude_docs"]


def test_nav_aponta_para_arquivos_existentes():
    nav = carregar_mkdocs()["nav"]
    ausentes = [a for a in arquivos_do_nav(nav) if not (RAIZ / "docs" / a).is_file()]
    assert not ausentes, f"entradas do nav sem arquivo em docs/: {ausentes}"


@pytest.mark.parametrize("readme", READMES, ids=lambda p: p.parent.name)
def test_todo_cenario_tem_pagina_e_entrada_no_nav(readme: Path):
    pasta = readme.parent.name
    numero = pasta.split("-")[0]
    pagina = RAIZ / "docs" / "cenarios" / f"{numero}.md"
    assert pagina.is_file(), f"falta docs/cenarios/{numero}.md"
    esperado = f'{{% include-markdown "../../cenarios/{pasta}/README.md" %}}'
    assert pagina.read_text(encoding="utf-8").strip() == esperado
    assert f"cenarios/{numero}.md" in arquivos_do_nav(carregar_mkdocs()["nav"])


@pytest.mark.parametrize("readme", READMES, ids=lambda p: p.parent.name)
def test_readme_de_cenario_tem_secoes_obrigatorias(readme: Path):
    encontradas = re.findall(r"^## .+$", readme.read_text(encoding="utf-8"), flags=re.M)
    assert encontradas == SECOES


PAGINAS = sorted(p for p in (RAIZ / "docs").rglob("*.md") if "superpowers" not in p.parts) + READMES
IMAGEM = re.compile(r"!\[(?P<alt>[^\]]*)\]\((?P<alvo>[^)\s]+)\)")


@pytest.mark.parametrize("pagina", PAGINAS, ids=lambda p: str(p.relative_to(RAIZ)))
def test_pagina_nao_usa_mermaid(pagina: Path):
    assert "```mermaid" not in pagina.read_text(encoding="utf-8")


@pytest.mark.parametrize("pagina", PAGINAS, ids=lambda p: str(p.relative_to(RAIZ)))
def test_imagens_existem_e_tem_texto_alternativo(pagina: Path):
    for imagem in IMAGEM.finditer(pagina.read_text(encoding="utf-8")):
        alvo = imagem.group("alvo")
        if alvo.startswith("http"):
            continue
        assert imagem.group("alt").strip(), f"imagem sem texto alternativo: {alvo}"
        assert (pagina.parent / alvo).resolve().is_file(), f"imagem inexistente: {alvo}"


@pytest.mark.parametrize(
    "svg", sorted((RAIZ / "docs" / "assets" / "images").glob("*.svg")), ids=lambda p: p.name
)
def test_svg_tem_titulo_e_descricao(svg: Path):
    texto = svg.read_text(encoding="utf-8")
    assert "<title" in texto and "<desc" in texto


def _modulo_ficha():
    import importlib.util

    caminho = RAIZ / "hooks" / "ficha_pratica.py"
    especificacao = importlib.util.spec_from_file_location("ficha_pratica", caminho)
    modulo = importlib.util.module_from_spec(especificacao)
    especificacao.loader.exec_module(modulo)
    return modulo


def test_ficha_cobre_todos_os_cenarios():
    ficha = _modulo_ficha()
    cenarios = sorted(p.name[:2] for p in (RAIZ / "cenarios").iterdir() if p.is_dir() and p.name[:2].isdigit())
    assert sorted(ficha.FICHAS) == cenarios
    assert sorted(ficha.TITULOS) == cenarios


@pytest.mark.parametrize("numero", [f"{n:02d}" for n in range(1, 22)])
def test_ficha_tem_fase_nivel_e_relacionadas_validos(numero):
    ficha = _modulo_ficha()
    fase, nivel, relacionadas = ficha.FICHAS[numero]
    assert fase in ficha.FASES
    assert 1 <= nivel <= 3
    assert relacionadas and numero not in relacionadas
    assert all(r in ficha.FICHAS for r in relacionadas)
    if fase in (1, 2):
        assert nivel == 1
    elif fase in (3, 4):
        assert nivel == 2
    elif fase in (5, 6):
        assert nivel == 3


def test_ficha_entra_logo_abaixo_do_titulo():
    ficha = _modulo_ficha()

    class Arquivo:
        src_uri = "cenarios/10.md"

    class Pagina:
        file = Arquivo()

    resultado = ficha.on_page_markdown("# Título\n\nTexto.", Pagina(), None, None)
    linhas = resultado.split("\n")
    assert linhas[0] == "# Título"
    assert 'class="ficha-pratica"' in linhas[2]
    assert "Avançado" in resultado and "(11.md)" in resultado
