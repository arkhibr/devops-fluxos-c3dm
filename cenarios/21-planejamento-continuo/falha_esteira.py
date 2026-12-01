"""Descreve uma execução concluída de workflow na main e diz se a issue de falha deve ficar aberta.

O workflow `21-planejamento.yml` roda este script a cada execução concluída de um workflow
monitorado. O script não mexe em issues: ele grava o corpo da issue num arquivo e devolve, pelas
saídas do passo, o estado desejado (`aberta`, `fechada` ou vazio para não fazer nada), o título e o
comentário de fechamento. Quem abre, atualiza ou fecha a issue é a composite action `issue-unica`.

Uso no workflow (as variáveis vêm de github.event.workflow_run):
    python3 falha_esteira.py --saida corpo.md
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys

ROTULO = "falha-esteira"
FALHAS = {"failure", "timed_out", "startup_failure"}
SUCESSO = "success"
LINHAS_DE_LOG = 30
LARGURA_MAXIMA = 300
CARIMBO = re.compile(r"^\d{4}-\d\d-\d\dT[\d:.]+Z ")
CORES_ANSI = re.compile(r"\x1b\[[0-9;]*m")


# Regras puras, cobertas pelos testes da esteira.

def estado_desejado(conclusao: str) -> str:
    """`aberta` quando falhou, `fechada` quando passou, vazio para cancelada, ignorada ou neutra."""
    if conclusao in FALHAS:
        return "aberta"
    if conclusao == SUCESSO:
        return "fechada"
    return ""


def obsoleta(run_id: int, recentes: list[dict]) -> bool:
    """Verdadeiro se outra execução mais nova do mesmo workflow na main já terminou com resultado.

    Os eventos workflow_run podem chegar fora de ordem. Sem esta verificação, a falha de uma
    execução antiga reabriria a issue depois que uma execução mais nova já passou.
    """
    return any(
        r["databaseId"] > run_id
        and r.get("event") != "pull_request"
        and (r.get("conclusion") in FALHAS or r.get("conclusion") == SUCESSO)
        for r in recentes
    )


def etapas_com_falha(jobs: list[dict]) -> list[tuple[str, str, str]]:
    """(job, passo, link do job) de cada job que falhou. O passo fica vazio se o GitHub não o informar."""
    saida = []
    for job in jobs:
        if job.get("conclusion") not in FALHAS:
            continue
        passos = [p["name"] for p in job.get("steps") or [] if p.get("conclusion") in FALHAS]
        saida.append((job["name"], passos[0] if passos else "", job.get("url", "")))
    return saida


def trecho_log(log: str, limite: int = LINHAS_DE_LOG) -> str:
    """Últimas linhas do log dos passos com falha, sem o prefixo job/passo, o carimbo de hora e as cores."""
    linhas = []
    for linha in log.splitlines():
        conteudo = linha.split("\t", 2)[-1]
        conteudo = CORES_ANSI.sub("", CARIMBO.sub("", conteudo)).rstrip()
        if conteudo:
            linhas.append(conteudo[:LARGURA_MAXIMA])
    # Três crases dentro do log fechariam o bloco de código da issue antes da hora.
    return "\n".join(linhas[-limite:]).replace("```", "'''")


def titulo(workflow: str) -> str:
    return f"Falha na esteira: {workflow}"


def corpo(workflow: str, conclusao: str, url: str, sha: str, repositorio: str,
          etapas: list[tuple[str, str, str]], trecho: str) -> str:
    link_commit = f"[`{sha[:7]}`](https://github.com/{repositorio}/commit/{sha})" if repositorio else f"`{sha[:7]}`"
    linhas_etapas = [
        f"- **{job}**" + (f", passo *{passo}*" if passo else "") + (f" ([job]({link}))" if link else "")
        for job, passo, link in etapas
    ] or ["- O GitHub não informou o job que falhou. Consulte a execução."]
    return "\n".join([
        f"O workflow **{workflow}** terminou com `{conclusao}` no ramo `main`.",
        "",
        f"- **Execução:** {url}",
        f"- **Commit:** {link_commit}",
        "",
        "### Onde falhou",
        "",
        *linhas_etapas,
        "",
        f"### Últimas {LINHAS_DE_LOG} linhas do log com falha",
        "",
        "```text",
        trecho or "(o log não estava disponível)",
        "```",
        "",
        f"Esta issue é mantida pelo workflow `21 Planejamento contínuo`. Uma nova falha de **{workflow}** "
        "atualiza este texto, e a próxima execução bem-sucedida fecha a issue.",
    ])


def comentario_fechamento(url: str, sha: str) -> str:
    return f"A execução {url} passou no commit {sha[:7]}. Fechada automaticamente."


# Execução: dados coletados com gh, decisão aplicada pela composite action issue-unica.

def _gh(*args: str) -> str:
    resultado = subprocess.run(["gh", *args], text=True, capture_output=True)
    if resultado.returncode != 0:
        sys.stderr.write(resultado.stderr)
        raise subprocess.CalledProcessError(resultado.returncode, ["gh", *args])
    return resultado.stdout


def _log_com_falha(run_id: int, tentativa: str) -> str:
    # O log pode ter expirado ou não existir (startup_failure). A issue sai sem ele, em vez de não sair.
    try:
        return _gh("run", "view", str(run_id), "--attempt", tentativa, "--log-failed")
    except subprocess.CalledProcessError:
        return ""


def _saida(**valores: str) -> None:
    destino = os.environ.get("GITHUB_OUTPUT")
    if destino:
        with open(destino, "a", encoding="utf-8") as arquivo:
            for chave, valor in valores.items():
                arquivo.write(f"{chave}={valor}\n")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--saida", required=True, help="arquivo onde o corpo da issue é gravado")
    args = parser.parse_args(argv)

    env = os.environ
    workflow, conclusao = env["WORKFLOW"], env["CONCLUSAO"]
    run_id, tentativa = int(env["RUN_ID"]), env.get("TENTATIVA", "1")
    url, sha, repositorio = env["URL"], env["SHA"], env.get("GITHUB_REPOSITORY", "")

    estado = estado_desejado(conclusao)
    if estado:
        recentes = json.loads(_gh("run", "list", "--workflow", env["WORKFLOW_ID"], "--branch", "main",
                                  "--limit", "20", "--json", "databaseId,conclusion,event"))
        if obsoleta(run_id, recentes):
            print(f"Há execução mais nova de {workflow} concluída na main. Nada a fazer.")
            estado = ""

    texto = ""
    if estado == "aberta":
        jobs = json.loads(_gh("run", "view", str(run_id), "--attempt", tentativa, "--json", "jobs"))["jobs"]
        texto = corpo(workflow, conclusao, url, sha, repositorio,
                      etapas_com_falha(jobs), trecho_log(_log_com_falha(run_id, tentativa)))
    with open(args.saida, "w", encoding="utf-8") as arquivo:
        arquivo.write(texto)

    print(f"{workflow}: conclusão {conclusao}; estado desejado da issue: {estado or 'nenhum'}")
    _saida(estado=estado, titulo=titulo(workflow), comentario=comentario_fechamento(url, sha))
    return 0


if __name__ == "__main__":
    sys.exit(main())
