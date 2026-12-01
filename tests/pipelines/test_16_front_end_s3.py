"""Testes do cenário 16: publicação do front-end em S3 por ambiente, contra o emulador."""
import os
import re

from workflows import RAIZ, carregar_workflow, jobs, passos

ARQUIVO = "16-front-end-s3.yml"
PASTA = RAIZ / "cenarios" / "16-front-end-s3"
WEB = RAIZ / "apps" / "web"
GUARDA = "github.event_name != 'pull_request'"


def _wf():
    return carregar_workflow(ARQUIVO)


def _indice(job: str, trecho: str) -> int:
    return next(i for i, p in enumerate(passos(_wf(), job)) if trecho in p.get("run", ""))


def test_16_gatilhos_incluem_web_infra_do_15_e_o_cenario():
    wf = _wf()
    assert wf["permissions"] == {"contents": "read"}
    assert set(wf["on"]) == {"pull_request", "push", "workflow_dispatch"}
    assert wf["on"]["push"]["branches"] == ["main"]
    for evento in ("pull_request", "push"):
        caminhos = wf["on"][evento]["paths"]
        for caminho in ("apps/web/**", "cenarios/15-infraestrutura-como-codigo/infra/**", "cenarios/16-front-end-s3/**"):
            assert caminho in caminhos, (evento, caminho)


def test_16_nenhum_segredo_nem_token():
    texto = (RAIZ / ".github" / "workflows" / ARQUIVO).read_text(encoding="utf-8")
    assert "secrets." not in texto
    assert "LOCALSTACK_AUTH_TOKEN" not in texto
    for definicao in jobs(_wf()).values():
        assert "permissions" not in definicao


def test_16_compila_uma_unica_vez_com_a_versao_do_commit():
    wf = _wf()
    assert set(jobs(wf)) == {"construir", "publicar"}
    compilacoes = [
        (job, p) for job in jobs(wf) for p in passos(wf, job) if "npm run build" in p.get("run", "")
    ]
    assert len(compilacoes) == 1
    job, passo = compilacoes[0]
    assert job == "construir"
    assert passo["env"]["VERSAO_WEB"] == "${{ github.sha }}"
    upload = next(p for p in passos(wf, "construir") if p.get("uses", "").startswith("actions/upload-artifact@"))
    assert upload["with"]["path"] == "apps/web/dist"
    assert upload["with"]["if-no-files-found"] == "error"


def test_16_publicacao_usa_o_artefato_do_job_de_compilacao():
    wf = _wf()
    publicar = wf["jobs"]["publicar"]
    assert publicar["needs"] == "construir"
    assert "npm" not in str(passos(wf, "publicar"))
    upload = next(p for p in passos(wf, "construir") if p.get("uses", "").startswith("actions/upload-artifact@"))
    download = next(p for p in passos(wf, "publicar") if p.get("uses", "").startswith("actions/download-artifact@"))
    assert download["with"]["name"] == upload["with"]["name"]
    assert publicar["env"]["VERSAO"] == "${{ github.sha }}"


def test_16_mesmo_emulador_e_mesmo_terraform_do_cenario_15():
    wf15 = carregar_workflow("15-iac.yml")
    wf = _wf()
    assert wf["jobs"]["publicar"]["services"] == wf15["jobs"]["terraform"]["services"]
    tf = next(p for p in passos(wf, "publicar") if p.get("uses", "").startswith("hashicorp/setup-terraform@"))
    tf15 = next(p for p in passos(wf15, "terraform") if p.get("uses", "").startswith("hashicorp/setup-terraform@"))
    assert tf == tf15
    infra = passos(wf, "publicar")[_indice("publicar", "terraform apply")]
    assert infra["working-directory"] == "cenarios/15-infraestrutura-como-codigo/infra"
    assert "terraform init -lockfile=readonly" in infra["run"]
    assert "-var-file=../emulador.tfvars" in infra["run"]


def test_16_homologacao_antes_de_producao_e_producao_so_fora_de_pr():
    lista = passos(_wf(), "publicar")
    infra = _indice("publicar", "terraform apply")
    ordem = [
        _indice("publicar", "publicar.sh \"$PREFIXO\" homologacao"),
        _indice("publicar", "conferir-publicacao.sh \"$PREFIXO\" homologacao"),
        _indice("publicar", "publicar.sh \"$PREFIXO\" producao"),
        _indice("publicar", "conferir-publicacao.sh \"$PREFIXO\" producao"),
    ]
    assert infra < ordem[0] and ordem == sorted(ordem) and ordem[-1] == len(lista) - 1
    for i in ordem:
        assert lista[i]["env"]["AWS_ENDPOINT_URL"] == "http://localhost:5000"
        assert "web-dist" in lista[i]["run"] and "$VERSAO" in lista[i]["run"]
    assert "if" not in lista[ordem[0]] and "if" not in lista[ordem[1]]
    assert lista[ordem[2]]["if"] == GUARDA and lista[ordem[3]]["if"] == GUARDA


def test_16_versao_entra_no_index_html_pela_compilacao():
    assert '<meta name="versao" content="%VERSAO_WEB%" />' in (WEB / "index.html").read_text(encoding="utf-8")
    config = (WEB / "vite.config.ts").read_text(encoding="utf-8")
    assert "process.env.VERSAO_WEB" in config and "transformIndexHtml" in config


def _script(nome: str) -> str:
    caminho = PASTA / nome
    assert os.access(caminho, os.X_OK), nome
    texto = caminho.read_text(encoding="utf-8")
    assert texto.startswith("#!/usr/bin/env bash\n") and "set -euo pipefail" in texto
    return texto


def test_16_publicacao_le_a_configuracao_do_ssm():
    texto = _script("publicar.sh")
    assert re.search(r"ssm get-parameter --name \"/\$\{prefixo\}/\$\{ambiente\}/\$1\"", texto)
    assert "parametro bucket_web" in texto and "parametro app_env" in texto
    assert "c3dm-exemplo" not in texto
    sync = texto.index("aws s3 sync")
    indice = texto.index('"s3://${bucket}/index.html"')
    config = texto.index('"s3://${bucket}/config.json"')
    assert sync < indice < config
    assert "--exclude index.html" in texto and "immutable" in texto
    assert texto.count('--cache-control "no-cache"') == 2


def test_16_conferencia_baixa_o_index_html_e_compara_com_o_artefato():
    texto = _script("conferir-publicacao.sh")
    assert 'aws s3 cp "s3://${bucket}/index.html"' in texto
    assert '<meta name="versao" content=' in texto
    assert "cmp -s" in texto and "find \"$dist\" -type f" in texto
    assert "config.json" in texto and "jq -r .ambiente" in texto
    assert "head-object" in texto and "CacheControl" in texto
