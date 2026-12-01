"""Testes do cenário 15: infraestrutura como código com Terraform e emulador da AWS."""
import os
import re

from workflows import RAIZ, carregar_workflow, jobs, passos

ARQUIVO = "15-iac.yml"
PASTA = RAIZ / "cenarios" / "15-infraestrutura-como-codigo"
INFRA = PASTA / "infra"
MODULO = INFRA / "modulos" / "ambiente"
PADRAO_IMAGEM = re.compile(r"^[\w./-]+:[\w.-]+@sha256:[0-9a-f]{64}$")


def _passos():
    return passos(carregar_workflow(ARQUIVO), "terraform")


def _indice(trecho: str) -> int:
    return next(i for i, p in enumerate(_passos()) if trecho in p.get("run", ""))


def _tf(*caminhos) -> str:
    return "\n".join(p.read_text(encoding="utf-8") for p in caminhos)


def test_15_gatilhos_e_permissoes_somente_leitura():
    wf = carregar_workflow(ARQUIVO)
    assert wf["permissions"] == {"contents": "read"}
    assert set(wf["on"]) == {"pull_request", "push", "workflow_dispatch"}
    assert wf["on"]["push"]["branches"] == ["main"]
    for evento in ("pull_request", "push"):
        assert "cenarios/15-infraestrutura-como-codigo/**" in wf["on"][evento]["paths"]
    assert set(jobs(wf)) == {"terraform"}
    assert "permissions" not in wf["jobs"]["terraform"]


def test_15_emulador_fixado_por_digest_e_sem_token():
    wf = carregar_workflow(ARQUIVO)
    servicos = wf["jobs"]["terraform"]["services"]
    assert set(servicos) == {"aws"}
    imagem = servicos["aws"]["image"]
    assert imagem.startswith("motoserver/moto:") and PADRAO_IMAGEM.match(imagem)
    assert servicos["aws"]["ports"] == ["5000:5000"]
    texto = (RAIZ / ".github" / "workflows" / ARQUIVO).read_text(encoding="utf-8")
    assert "secrets." not in texto
    assert "LOCALSTACK_AUTH_TOKEN" not in texto


def test_15_versao_do_terraform_fixada_e_sem_wrapper():
    setup = next(p for p in _passos() if p.get("uses", "").startswith("hashicorp/setup-terraform@"))
    assert re.fullmatch(r"\d+\.\d+\.\d+", str(setup["with"]["terraform_version"]))
    assert setup["with"]["terraform_wrapper"] is False


def test_15_verificacoes_antes_do_plano():
    fmt = _indice("terraform fmt -check -recursive")
    init = _indice("terraform init -lockfile=readonly")
    validate = _indice("terraform validate")
    plano = _indice("-out=plano.tfplan")
    assert fmt < init < validate < plano
    assert "-var-file=../emulador.tfvars" in _passos()[plano]["run"]


def test_15_plano_publicado_no_resumo_em_todo_evento():
    lista = _passos()
    resumo = lista[_indice("GITHUB_STEP_SUMMARY")]
    assert "terraform show -no-color plano.tfplan" in resumo["run"]
    assert "if" not in resumo
    assert _indice("-out=plano.tfplan") < lista.index(resumo)


def test_15_apply_so_fora_de_pull_request_e_do_plano_salvo():
    lista = _passos()
    aplicar = lista[_indice("terraform apply")]
    assert aplicar["run"].strip() == "terraform apply plano.tfplan"
    assert aplicar["if"] == "github.event_name != 'pull_request'"
    for passo in lista:
        if "apply" in passo.get("run", "") or "conferir-recursos.sh" in passo.get("run", ""):
            assert passo.get("if") == "github.event_name != 'pull_request'"


def test_15_confere_recursos_e_idempotencia_depois_do_apply():
    lista = _passos()
    aplicar = _indice("terraform apply")
    conferir = _indice("conferir-recursos.sh")
    idempotencia = _indice("-detailed-exitcode")
    assert aplicar < conferir < idempotencia == len(lista) - 1
    assert lista[conferir]["env"]["AWS_ENDPOINT_URL"] == "http://localhost:5000"
    assert "homologacao producao" in lista[conferir]["run"]
    assert lista[idempotencia]["if"] == "github.event_name != 'pull_request'"


def test_15_lock_do_provedor_versionado():
    lock = (INFRA / ".terraform.lock.hcl").read_text(encoding="utf-8")
    assert 'provider "registry.terraform.io/hashicorp/aws"' in lock
    assert "h1:" in lock
    versoes = _tf(INFRA / "versions.tf")
    assert 'source  = "hashicorp/aws"' in versoes and "required_version" in versoes


def test_15_provedor_sem_credencial_e_com_endpoint_variavel():
    provedor = _tf(INFRA / "provider.tf")
    for chave in ("access_key", "secret_key", "token", "profile"):
        assert not re.search(rf"^\s*{chave}\s*=", provedor, re.M), chave
    for servico in ("s3", "s3control", "ssm", "sts"):
        assert re.search(rf"^\s*{servico}\s*=\s*var\.endpoint_emulador$", provedor, re.M), servico
    variaveis = _tf(INFRA / "variables.tf")
    assert re.search(r'variable "endpoint_emulador" \{[^}]*default\s*=\s*null', variaveis, re.S)
    emulador = _tf(PASTA / "emulador.tfvars")
    assert 'endpoint_emulador = "http://localhost:5000"' in emulador
    assert 'prefixo           = "c3dm-exemplo"' in emulador


def test_15_modulo_por_ambiente_com_bucket_e_parametros():
    raiz = _tf(INFRA / "main.tf")
    assert 'source   = "./modulos/ambiente"' in raiz and "for_each = var.ambientes" in raiz
    assert re.search(r'default\s*=\s*\["homologacao", "producao"\]', _tf(INFRA / "variables.tf"))
    modulo = _tf(MODULO / "main.tf")
    for recurso in (
        'resource "aws_s3_bucket" "web"',
        'resource "aws_s3_bucket_versioning" "web"',
        'resource "aws_s3_bucket_public_access_block" "web"',
        'resource "aws_ssm_parameter" "app_env"',
        'resource "aws_ssm_parameter" "bucket_web"',
    ):
        assert recurso in modulo, recurso
    assert '"${var.prefixo}-${var.ambiente}-web"' in modulo
    assert '"/${var.prefixo}/${var.ambiente}"' in modulo


def test_15_script_de_conferencia():
    script = PASTA / "conferir-recursos.sh"
    assert os.access(script, os.X_OK)
    texto = script.read_text(encoding="utf-8")
    assert texto.startswith("#!/usr/bin/env bash\n") and "set -euo pipefail" in texto
    for comando in ("head-bucket", "get-bucket-versioning", "get-public-access-block", "ssm get-parameter"):
        assert comando in texto, comando


def test_15_estado_e_plano_fora_do_repositorio():
    ignorados = (RAIZ / ".gitignore").read_text(encoding="utf-8").splitlines()
    for padrao in (".terraform/", "*.tfstate", "*.tfstate.*", "*.tfplan"):
        assert padrao in ignorados, padrao
