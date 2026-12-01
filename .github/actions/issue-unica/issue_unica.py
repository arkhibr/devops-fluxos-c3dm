"""Mantém no máximo uma issue aberta por rótulo e chave, convergindo pelo estado desejado.

A decisão é tomada pelo estado, e não pelo evento: a cada execução o script compara o que deveria
existir (uma issue aberta ou nenhuma) com o que existe (issues abertas com o rótulo e a chave) e
converge para o estado desejado. Executar duas vezes produz o mesmo resultado, o que garante que
não haja duplicatas. Quando já existem várias, a mais antiga é mantida e as outras são fechadas.

A chave permite que um mesmo rótulo agrupe várias issues independentes, uma por chave. Ela fica
num comentário HTML invisível no corpo da issue, porque a busca do GitHub não filtra por título exato.

Este módulo é usado pela composite action `issue-unica` (cenário 21) e importado pelo
`cenarios/01-versionamento-semantico/release_pendente.py` (cenário 01).

Uso pela linha de comando, normalmente através do action.yml:
    python3 issue_unica.py --rotulo falha-esteira --chave "03 API .NET" --estado aberta \\
        --titulo "Falha na esteira: 03 API .NET" --corpo-arquivo corpo.md
    python3 issue_unica.py --rotulo falha-esteira --chave "03 API .NET" --estado fechada \\
        --comentario-fechamento "A execução seguinte passou."
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from dataclasses import dataclass, field

ABERTA, FECHADA = "aberta", "fechada"


@dataclass
class Decisao:
    """Ação a aplicar: `nada`, `criar`, `atualizar` ou `fechar`."""

    acao: str
    numero: int | None = None
    fechar: list[int] = field(default_factory=list)


def marcador(chave: str) -> str:
    """Comentário HTML que identifica a issue de uma chave dentro do rótulo."""
    return f"<!-- issue-unica: {chave} -->" if chave else ""


def com_marcador(texto: str, chave: str) -> str:
    return f"{texto.rstrip()}\n\n{marcador(chave)}\n" if chave else texto


def decidir(deve_existir: bool, abertas: list[int]) -> Decisao:
    """Converge para no máximo uma issue aberta, a mais antiga, quando ela deve existir."""
    ordenadas = sorted(abertas)
    if not deve_existir:
        return Decisao("fechar", fechar=ordenadas) if ordenadas else Decisao("nada")
    if not ordenadas:
        return Decisao("criar")
    return Decisao("atualizar", numero=ordenadas[0], fechar=ordenadas[1:])


class GitHub:
    """Operações sobre issues pela CLI `gh`. Os testes trocam esta classe por uma versão em memória."""

    def __init__(self, rotulo: str, chave: str = "", cor: str = "D93F0B", descricao: str = ""):
        self.rotulo, self.chave, self.cor, self.descricao = rotulo, chave, cor, descricao

    def _gh(self, *args: str, entrada: str | None = None) -> str:
        # Erro do gh é erro real: o stderr vai para o log e a exceção reprova o passo.
        resultado = subprocess.run(["gh", *args], input=entrada, text=True, capture_output=True)
        if resultado.returncode != 0:
            sys.stderr.write(resultado.stderr)
            raise subprocess.CalledProcessError(resultado.returncode, ["gh", *args])
        return resultado.stdout

    def garantir_rotulo(self) -> None:
        self._gh("label", "create", self.rotulo, "--color", self.cor, "--description", self.descricao, "--force")

    def abertas(self) -> list[int]:
        saida = self._gh("issue", "list", "--label", self.rotulo, "--state", "open",
                         "--json", "number,body", "--limit", "100")
        procurado = marcador(self.chave)
        return [item["number"] for item in json.loads(saida) if procurado in (item.get("body") or "")]

    def criar(self, titulo: str, texto: str) -> int:
        url = self._gh("issue", "create", "--title", titulo, "--label", self.rotulo, "--body-file", "-",
                       entrada=com_marcador(texto, self.chave))
        return int(url.strip().rsplit("/", 1)[-1])

    def atualizar(self, numero: int, titulo: str, texto: str) -> None:
        self._gh("issue", "edit", str(numero), "--title", titulo, "--body-file", "-",
                 entrada=com_marcador(texto, self.chave))

    def fechar(self, numero: int, comentario: str) -> None:
        self._gh("issue", "close", str(numero), "--comment", comentario)


def aplicar(decisao: Decisao, github, titulo: str = "", texto: str = "", motivo: str = "") -> int | None:
    """Executa a decisão e devolve o número da issue que ficou aberta, se houver."""
    numero = decisao.numero
    if decisao.acao == "criar":
        numero = github.criar(titulo, texto)
    elif decisao.acao == "atualizar":
        github.atualizar(decisao.numero, titulo, texto)
    for duplicada in decisao.fechar:
        github.fechar(duplicada, f"Duplicada de #{decisao.numero}." if decisao.numero else motivo)
    return numero


def convergir(github, deve_existir: bool, titulo: str = "", texto: str = "",
              motivo: str = "") -> tuple[Decisao, int | None]:
    """Lê as issues abertas, decide e aplica. Cria o rótulo apenas quando vai usá-lo."""
    decisao = decidir(deve_existir, github.abertas())
    if decisao.acao in ("criar", "atualizar"):
        github.garantir_rotulo()
    return decisao, aplicar(decisao, github, titulo, texto, motivo)


def _saida(**valores: object) -> None:
    destino = os.environ.get("GITHUB_OUTPUT")
    if destino:
        with open(destino, "a", encoding="utf-8") as arquivo:
            for chave, valor in valores.items():
                arquivo.write(f"{chave}={'' if valor is None else valor}\n")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--rotulo", required=True)
    parser.add_argument("--chave", default="")
    parser.add_argument("--estado", required=True, choices=[ABERTA, FECHADA])
    parser.add_argument("--titulo", default="")
    parser.add_argument("--corpo-arquivo", default="")
    parser.add_argument("--comentario-fechamento", default="Situação resolvida.")
    parser.add_argument("--cor", default="D93F0B")
    parser.add_argument("--descricao-rotulo", default="")
    args = parser.parse_args(argv)

    deve_existir = args.estado == ABERTA
    if deve_existir and not (args.titulo and args.corpo_arquivo):
        parser.error("--estado aberta exige --titulo e --corpo-arquivo")
    texto = ""
    if deve_existir:
        with open(args.corpo_arquivo, encoding="utf-8") as arquivo:
            texto = arquivo.read()

    github = GitHub(args.rotulo, args.chave, args.cor, args.descricao_rotulo)
    decisao, numero = convergir(github, deve_existir, args.titulo, texto, args.comentario_fechamento)
    print(f"Issue {args.rotulo} [{args.chave or 'sem chave'}]: {decisao.acao}; "
          f"aberta: {numero or 'nenhuma'}; fechadas: {decisao.fechar or 'nenhuma'}")
    _saida(acao=decisao.acao, numero=numero)
    return 0


if __name__ == "__main__":
    sys.exit(main())
