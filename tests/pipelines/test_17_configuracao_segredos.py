"""Testes do cenário 17: configuração e segredos da AWS (SSM e Secrets Manager)."""
import os
import re

import yaml

from workflows import RAIZ, carregar_workflow, jobs, passos

ARQUIVO = "17-configuracao-segredos.yml"
PASTA = RAIZ / "cenarios" / "17-configuracao-segredos-aws"
INFRA = PASTA / "infra"
API = RAIZ / "apps" / "api" / "Api"
PADRAO_IMAGEM = re.compile(r"^[\w./-]+:[\w.-]+@sha256:[0-9a-f]{64}$")


def _wf():
    return carregar_workflow(ARQUIVO)


def _passos():
    return passos(_wf(), "ambiente")


def _indice(trecho: str) -> int:
    return next(i for i, p in enumerate(_passos()) if trecho in p.get("run", ""))


def _ler(caminho) -> str:
    return caminho.read_text(encoding="utf-8")


def test_17_gatilhos_e_permissoes_somente_leitura():
    wf = _wf()
    assert wf["permissions"] == {"contents": "read"}
    assert set(wf["on"]) == {"pull_request", "push", "workflow_dispatch"}
    assert wf["on"]["push"]["branches"] == ["main"]
    for evento in ("pull_request", "push"):
        caminhos = wf["on"][evento]["paths"]
        for caminho in (
            "cenarios/17-configuracao-segredos-aws/**",
            "cenarios/15-infraestrutura-como-codigo/infra/modulos/**",
            "apps/api/**",
        ):
            assert caminho in caminhos, caminho
    assert set(jobs(wf)) == {"ambiente"}
    assert "permissions" not in wf["jobs"]["ambiente"]


def test_17_um_job_por_ambiente():
    job = _wf()["jobs"]["ambiente"]
    assert job["strategy"]["matrix"]["ambiente"] == ["homologacao", "producao"]
    assert job["strategy"]["fail-fast"] is False
    assert job["env"]["AMBIENTE"] == "${{ matrix.ambiente }}"


def test_17_mesmo_emulador_do_cenario_15_e_sem_segredo_externo():
    servicos = _wf()["jobs"]["ambiente"]["services"]
    imagem = servicos["aws"]["image"]
    assert PADRAO_IMAGEM.match(imagem)
    assert imagem == carregar_workflow("15-iac.yml")["jobs"]["terraform"]["services"]["aws"]["image"]
    texto = _ler(RAIZ / ".github" / "workflows" / ARQUIVO)
    assert "secrets." not in texto and "vars." not in texto
    assert "LOCALSTACK_AUTH_TOKEN" not in texto
    assert _wf()["env"]["AWS_ENDPOINT_URL"] == "http://localhost:5000"


def test_17_ordem_infraestrutura_token_api_conferencia():
    lista = _passos()
    terraform = _indice("terraform apply")
    token = _indice("gravar-token.sh")
    imagem = _indice("docker build")
    subir = _indice("compose -f \"$COMPOSE\" up")
    conferir = _indice("conferir-api.sh")
    assert terraform < token < subir < conferir
    assert imagem < subir
    assert "terraform init -lockfile=readonly" in lista[terraform]["run"]
    assert "-var-file=../emulador.tfvars" in lista[terraform]["run"]
    remover = lista[-1]
    assert "down" in remover["run"] and remover["if"] == "always()"


def test_17_reaproveita_o_modulo_do_cenario_15_e_cria_o_segredo_sem_valor():
    raiz = _ler(INFRA / "main.tf")
    assert 'source   = "../../15-infraestrutura-como-codigo/infra/modulos/ambiente"' in raiz
    assert 'resource "aws_secretsmanager_secret" "token_demonstracao"' in raiz
    assert '"${var.prefixo}/${each.key}/token_demonstracao"' in raiz
    # O valor do segredo nunca passa pelo Terraform, para não ficar no estado.
    for proibido in ("aws_secretsmanager_secret_version", "random_password", "secret_string"):
        assert proibido not in raiz, proibido
    provedor = _ler(INFRA / "provider.tf")
    for servico in ("s3", "s3control", "secretsmanager", "ssm", "sts"):
        assert re.search(rf"^\s*{servico}\s*=\s*var\.endpoint_emulador$", provedor, re.M), servico
    for chave in ("access_key", "secret_key", "token", "profile"):
        assert not re.search(rf"^\s*{chave}\s*=", provedor, re.M), chave
    lock = _ler(INFRA / ".terraform.lock.hcl")
    assert lock == _ler(RAIZ / "cenarios" / "15-infraestrutura-como-codigo" / "infra" / ".terraform.lock.hcl")


def test_17_script_grava_token_sem_exibir():
    script = PASTA / "gravar-token.sh"
    assert os.access(script, os.X_OK)
    texto = _ler(script)
    assert texto.startswith("#!/usr/bin/env bash\n") and "set -euo pipefail" in texto
    assert "openssl rand -hex 20 | tr -d '\\n'" in texto
    assert "--secret-string file:///dev/stdin" in texto
    assert "echo \"$token" not in texto and "--secret-string \"$" not in texto


def test_17_script_confere_ambiente_token_e_log_com_mascara():
    script = PASTA / "conferir-api.sh"
    assert os.access(script, os.X_OK)
    texto = _ler(script)
    assert texto.startswith("#!/usr/bin/env bash\n") and "set -euo pipefail" in texto
    mascara = texto.index("::add-mask::")
    assert texto.index("get-secret-value") < mascara < texto.index("X-Token-Demonstracao")
    for trecho in ("/api/v1/versao", "/api/v1/acesso", "ssm get-parameter", "logs --no-color"):
        assert trecho in texto, trecho


def test_17_compose_recebe_so_onde_ler_e_nao_valores():
    compose = yaml.safe_load(_ler(PASTA / "compose.yml"))
    api = compose["services"]["api"]
    assert api["image"] == "c3dm-api:local"
    ambiente = api["environment"]
    assert ambiente["AWS_SSM_CAMINHO"].endswith("/")
    assert "token_demonstracao" in ambiente["AWS_SEGREDO_TOKEN"]
    for chave in ("APP_ENV", "APP_TOKEN_DEMONSTRACAO", "TOKEN_DEMONSTRACAO"):
        assert chave not in ambiente, chave


def test_17_api_le_ssm_e_secrets_manager_so_quando_configurada():
    projeto = _ler(API / "Api.csproj")
    assert 'Include="Amazon.Extensions.Configuration.SystemsManager"' in projeto
    codigo = _ler(API / "ConfiguracaoAws.cs")
    for trecho in ('"AWS_SSM_CAMINHO"', '"AWS_SEGREDO_TOKEN"', '"/aws/reference/secretsmanager/"'):
        assert trecho in codigo, trecho
    programa = _ler(API / "Program.cs")
    assert "builder.Configuration.AdicionarConfiguracaoAws();" in programa
    assert "CryptographicOperations.FixedTimeEquals" in programa
