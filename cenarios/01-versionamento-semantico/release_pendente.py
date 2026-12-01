"""Torna visível a release pendente quando o release-please não consegue abrir o pull request.

A decisão é tomada pelo estado, e não pelo evento: a cada execução o script compara o que deveria
existir (há ou não commits que geram versão desde a última tag) com o que existe (issues abertas
com o rótulo `release-pendente`) e converge para o estado desejado. Executar duas vezes produz o
mesmo resultado, o que garante uma única issue.

Uso:
    python3 release_pendente.py conciliar          # 01-release.yml, com o pull request bloqueado
    python3 release_pendente.py publicada --tag v1.2.3   # 01-tag-principal.yml, após publicar a tag
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from dataclasses import dataclass, field

ROTULO = "release-pendente"
COR_ROTULO = "FBCA04"
DESCRICAO_ROTULO = "Versão calculada aguardando publicação manual"
PADRAO_TAG = "v[0-9]*.[0-9]*.[0-9]*"

PATCH, MINOR, MAJOR = 1, 2, 3
CABECALHO = re.compile(r"^(?P<tipo>[a-z]+)(?:\([^)]*\))?(?P<quebra>!)?: ")
RODAPE_QUEBRA = re.compile(r"^BREAKING[ -]CHANGE: ", re.MULTILINE)


@dataclass(frozen=True)
class Commit:
    sha: str
    assunto: str
    corpo: str = ""


@dataclass
class Decisao:
    """Ação a aplicar: `nada`, `criar`, `atualizar` ou `fechar`."""

    acao: str
    numero: int | None = None
    fechar: list[int] = field(default_factory=list)


# Regras puras, cobertas pelos testes da esteira.

def nivel(commit: Commit) -> int:
    """0 quando o commit não gera versão, senão PATCH, MINOR ou MAJOR."""
    cabecalho = CABECALHO.match(commit.assunto)
    if not cabecalho:
        return 0
    if cabecalho["quebra"] or RODAPE_QUEBRA.search(commit.corpo):
        return MAJOR
    return {"feat": MINOR, "fix": PATCH}.get(cabecalho["tipo"], 0)


def commits_de_release(commits: list[Commit]) -> list[Commit]:
    return [c for c in commits if nivel(c)]


def sugerir_versao(atual: str, commits: list[Commit]) -> str | None:
    """Próxima versão pelo maior nível entre os commits, ou None se nenhum gera versão."""
    maior = max((nivel(c) for c in commits), default=0)
    if not maior:
        return None
    major, minor, patch = (int(n) for n in atual.lstrip("v").split("."))
    if maior == MAJOR:
        return f"{major + 1}.0.0"
    if maior == MINOR:
        return f"{major}.{minor + 1}.0"
    return f"{major}.{minor}.{patch + 1}"


def decidir(versao: str | None, abertas: list[int]) -> Decisao:
    """Converge para no máximo uma issue aberta, a mais antiga, quando há versão pendente."""
    ordenadas = sorted(abertas)
    if versao is None:
        return Decisao("fechar", fechar=ordenadas) if ordenadas else Decisao("nada")
    if not ordenadas:
        return Decisao("criar")
    return Decisao("atualizar", numero=ordenadas[0], fechar=ordenadas[1:])


def titulo(versao: str) -> str:
    return f"Release pendente: v{versao} aguarda publicação"


def comandos_publicacao(versao: str) -> str:
    """Procedimento de publicação manual, em um único lugar para o summary, a issue e o README."""
    return "\n".join([
        f"git switch -c release/v{versao} origin/main",
        f"echo {versao} > version.txt",
        f"printf '{{\\n  \".\": \"{versao}\"\\n}}\\n' > .release-please-manifest.json",
        f"# acrescente a seção {versao} no topo do CHANGELOG.md",
        "git add version.txt .release-please-manifest.json CHANGELOG.md",
        f'git commit -m "chore(main): release {versao}"',
        f"git push -u origin release/v{versao}",
        "gh pr create --fill",
        "# depois que o pull request for integrado:",
        f"gh release create v{versao} --target main --title v{versao} --generate-notes",
    ])


def corpo(atual: str, versao: str, commits: list[Commit], repositorio: str = "") -> str:
    base = f"https://github.com/{repositorio}/commit/" if repositorio else ""
    linhas = [f"- [`{c.sha[:7]}`]({base}{c.sha}) {c.assunto}" if base else f"- `{c.sha[:7]}` {c.assunto}"
              for c in commits]
    return "\n".join([
        "O `release-please` não abriu o pull request de release porque a organização não permite que o",
        "GitHub Actions crie pull requests (`PR_PELO_ACTIONS_BLOQUEADO=true`). Há versão a publicar.",
        "",
        f"- **Última versão publicada:** `v{atual}`",
        f"- **Versão sugerida:** `v{versao}` (estimativa pelos commits convencionais; confira antes de publicar)",
        "",
        f"### Commits que geram versão desde `v{atual}`",
        "",
        *linhas,
        "",
        "### Publicação manual",
        "",
        "```bash",
        comandos_publicacao(versao),
        "```",
        "",
        "Esta issue é mantida pelo workflow `01 Release` e fechada pelo `01 Tag principal` quando a tag é publicada.",
    ])


# Execução: estado coletado com git e aplicado com gh.

class GitHub:
    """Operações sobre issues pela CLI `gh`. Os testes trocam esta classe por uma versão em memória."""

    def _gh(self, *args: str, entrada: str | None = None) -> str:
        # Erro do gh é erro real: o stderr vai para o log e a exceção reprova o passo.
        resultado = subprocess.run(["gh", *args], input=entrada, text=True, capture_output=True)
        if resultado.returncode != 0:
            sys.stderr.write(resultado.stderr)
            raise subprocess.CalledProcessError(resultado.returncode, ["gh", *args])
        return resultado.stdout

    def garantir_rotulo(self) -> None:
        self._gh("label", "create", ROTULO, "--color", COR_ROTULO, "--description", DESCRICAO_ROTULO, "--force")

    def abertas(self) -> list[int]:
        saida = self._gh("issue", "list", "--label", ROTULO, "--state", "open", "--json", "number", "--limit", "100")
        return [item["number"] for item in json.loads(saida)]

    def criar(self, titulo_issue: str, texto: str) -> None:
        self._gh("issue", "create", "--title", titulo_issue, "--label", ROTULO, "--body-file", "-", entrada=texto)

    def atualizar(self, numero: int, titulo_issue: str, texto: str) -> None:
        self._gh("issue", "edit", str(numero), "--title", titulo_issue, "--body-file", "-", entrada=texto)

    def fechar(self, numero: int, comentario: str) -> None:
        self._gh("issue", "close", str(numero), "--comment", comentario)


def aplicar(decisao: Decisao, github, titulo_issue: str = "", texto: str = "", motivo: str = "") -> None:
    if decisao.acao == "criar":
        github.criar(titulo_issue, texto)
    elif decisao.acao == "atualizar":
        github.atualizar(decisao.numero, titulo_issue, texto)
    for numero in decisao.fechar:
        github.fechar(numero, f"Duplicada de #{decisao.numero}." if decisao.numero else motivo)


def conciliar(github, atual: str, commits: list[Commit], repositorio: str = "") -> tuple[Decisao, str | None, str]:
    """Decide e aplica. Devolve a decisão, a versão sugerida e o texto (vazio se não há pendência)."""
    versao = sugerir_versao(atual, commits)
    decisao = decidir(versao, github.abertas())
    texto = corpo(atual, versao, commits_de_release(commits), repositorio) if versao else ""
    if decisao.acao in ("criar", "atualizar"):
        github.garantir_rotulo()
    aplicar(decisao, github, titulo(versao) if versao else "", texto,
            motivo=f"Nenhum commit gera versão desde v{atual}. Nada a publicar.")
    return decisao, versao, texto


def publicada(github, tag: str) -> Decisao:
    decisao = decidir(None, github.abertas())
    aplicar(decisao, github, motivo=f"A tag {tag} foi publicada.")
    return decisao


def _git(*args: str) -> str:
    return subprocess.run(["git", *args], text=True, capture_output=True, check=True).stdout


def ler_estado_git() -> tuple[str, list[Commit]]:
    """Última tag vX.Y.Z alcançável a partir do HEAD e os commits posteriores a ela."""
    try:
        tag = _git("describe", "--tags", "--abbrev=0", "--match", PADRAO_TAG).strip()
        intervalo = [f"{tag}..HEAD"]
    except subprocess.CalledProcessError:
        tag, intervalo = "v0.0.0", ["HEAD"]
    saida = _git("log", "--format=%H%x1f%s%x1f%b%x1e", *intervalo)
    commits = [Commit(*registro.strip("\n").split("\x1f", 2)) for registro in saida.split("\x1e") if registro.strip()]
    return tag.lstrip("v"), commits


def _resumo(texto: str) -> None:
    destino = os.environ.get("GITHUB_STEP_SUMMARY")
    if destino:
        with open(destino, "a", encoding="utf-8") as arquivo:
            arquivo.write(texto + "\n")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="comando", required=True)
    sub.add_parser("conciliar", help="cria, atualiza ou fecha a issue conforme os commits desde a última tag")
    pub = sub.add_parser("publicada", help="fecha a issue porque a tag foi publicada")
    pub.add_argument("--tag", required=True)
    args = parser.parse_args(argv)
    github = GitHub()

    if args.comando == "publicada":
        decisao = publicada(github, args.tag)
        print(f"Issues {ROTULO} fechadas: {decisao.fechar or 'nenhuma'}")
        return 0

    atual, commits = ler_estado_git()
    decisao, versao, texto = conciliar(github, atual, commits, os.environ.get("GITHUB_REPOSITORY", ""))
    if versao:
        print(f"::warning title=Release pendente::v{versao} aguarda publicação manual. Veja o resumo da execução.")
        _resumo(f"## Release pendente: v{versao}\n\n{texto}")
    else:
        _resumo(f"## Sem release pendente\n\nNenhum commit gera versão desde `v{atual}`.")
    print(f"Ação sobre a issue {ROTULO}: {decisao.acao}; fechadas: {decisao.fechar or 'nenhuma'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
