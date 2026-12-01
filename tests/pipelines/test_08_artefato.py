"""Testes do cenário 08: imagem construída uma vez e promovida por tag."""
import os
import re
import subprocess

import pytest

from workflows import RAIZ, carregar_workflow, passos

ARQUIVO = "08-artefato.yml"
PREFIXO = "devops-fluxos-c3dm"
COMPONENTES = ("api", "web")


def _texto(job: str) -> str:
    return "\n".join(str(p) for p in passos(carregar_workflow(ARQUIVO), job))


def test_promover_nao_reconstroi():
    wf = carregar_workflow(ARQUIVO)
    lista = passos(wf, "promover")
    run = "\n".join(p.get("run", "") for p in lista)
    assert not re.search(r"docker build(?!x imagetools)", run)
    assert not any("build-push-action" in p.get("uses", "") for p in lista)
    assert "docker buildx imagetools create" in run


def test_promover_valida_entradas_por_env():
    wf = carregar_workflow(ARQUIVO)
    lista = passos(wf, "promover")
    for passo in lista:
        assert "${{ inputs." not in passo.get("run", ""), "entrada interpolada direto no script"
    validacao = [p for p in lista if "[0-9a-f]{7,40}" in p.get("run", "")]
    assert validacao and "inputs.sha" in str(validacao[0].get("env", {}))
    entradas = wf["on"]["workflow_dispatch"]["inputs"]
    assert entradas["ambiente"]["type"] == "choice"
    assert entradas["ambiente"]["options"] == ["homologacao", "producao"]
    assert entradas["sha"]["required"] is True


def test_publicacao_so_fora_de_pr():
    wf = carregar_workflow(ARQUIVO)
    for job in ("publicar", "promover"):
        definicao = wf["jobs"][job]
        assert definicao["permissions"]["packages"] == "write"
        assert "github.ref == 'refs/heads/main'" in definicao["if"]
        assert "||" not in definicao["if"]
    assert wf["permissions"] == {"contents": "read"}
    validar = wf["jobs"]["validar-imagem"]
    assert "packages" not in validar.get("permissions", {})
    assert not any("login-action" in p.get("uses", "") for p in passos(wf, "validar-imagem"))
    for passo in passos(wf, "validar-imagem"):
        if "build-push-action" in passo.get("uses", ""):
            assert passo["with"]["push"] is False


def test_tag_por_sha():
    wf = carregar_workflow(ARQUIVO)
    texto = _texto("publicar")
    assert "type=sha,prefix=sha-,format=short" in texto
    assert "ghcr.io/arkhibr/" in yaml_env(wf) or "ghcr.io/arkhibr/" in texto
    assert "latest" not in texto
    push = [p for p in passos(wf, "publicar") if "build-push-action" in p.get("uses", "")][0]
    assert push["with"]["push"] is True
    assert "org.opencontainers.image.source=https://github.com/arkhibr/devops-fluxos-c3dm" in push["with"]["labels"]
    assert re.search(r"login-action@[0-9a-f]{40}", _texto("publicar"))


def yaml_env(wf: dict) -> str:
    return str(wf.get("env", ""))


def test_nomes_das_imagens_e_paths():
    wf = carregar_workflow(ARQUIVO)
    texto = str(wf)
    assert f"ghcr.io/arkhibr/{PREFIXO}" in texto
    assert wf["jobs"]["publicar"]["strategy"]["matrix"]["componente"] == list(COMPONENTES)
    assert set(wf["jobs"]) == {"validar-imagem", "publicar", "promover"}
    for evento in ("pull_request", "push"):
        assert ".github/workflows/08-artefato.yml" in wf["on"][evento]["paths"]
    assert wf["on"]["push"]["branches"] == ["main"]


# Scripts de tag promovida, exercitados com um `docker` falso que guarda as tags em arquivos.

PASTA_SCRIPTS = RAIZ / "cenarios" / "08-artefato-unico"
IMAGEM = "ghcr.io/arkhibr/devops-fluxos-c3dm-api"
D1 = "sha256:" + "1" * 64
D2 = "sha256:" + "2" * 64

DOCKER_FALSO = r"""#!/usr/bin/env bash
# Registro em $REGISTRO_FALSO/<tag> e imagens locais em $REGISTRO_FALSO/local-<tag>.
set -euo pipefail
chave() { local ref="$1"; echo "${ref##*:}"; }
if [ "$1 $2 $3" = "buildx imagetools inspect" ]; then
  ref="$4"
  if [[ "$ref" == *@* ]]; then echo "\"${ref##*@}\""; exit 0; fi
  arquivo="$REGISTRO_FALSO/$(chave "$ref")"
  [ -f "$arquivo" ] || { echo "not found" >&2; exit 1; }
  echo "\"$(cat "$arquivo")\""
elif [ "$1 $2 $3" = "buildx imagetools create" ]; then
  destino="$5"; origem="$6"
  echo "${origem##*@}" > "$REGISTRO_FALSO/$(chave "$destino")"
elif [ "$1 $2" = "image inspect" ]; then
  cat "$REGISTRO_FALSO/local-$(chave "$3")"
else
  echo "comando inesperado: $*" >&2; exit 9
fi
"""


@pytest.fixture
def registro(tmp_path):
    bin_ = tmp_path / "bin"
    bin_.mkdir()
    docker = bin_ / "docker"
    docker.write_text(DOCKER_FALSO, encoding="utf-8")
    docker.chmod(0o755)
    estado = tmp_path / "registro"
    estado.mkdir()
    saida = tmp_path / "github_output"
    saida.write_text("", encoding="utf-8")
    env = {**os.environ, "PATH": f"{bin_}:{os.environ['PATH']}", "REGISTRO_FALSO": str(estado),
           "GITHUB_OUTPUT": str(saida)}

    def rodar(script, *args):
        return subprocess.run([str(PASTA_SCRIPTS / script), *args], env=env, capture_output=True, text=True)

    rodar.estado = estado
    rodar.saida = saida
    return rodar


def test_scripts_sao_executaveis():
    for nome in ("digest.sh", "promover-tag.sh", "conferir-digest.sh"):
        assert os.access(PASTA_SCRIPTS / nome, os.X_OK), nome


def test_digest_le_a_tag_e_reprova_tag_inexistente(registro):
    (registro.estado / "sha-abc1234").write_text(D1, encoding="utf-8")
    r = registro("digest.sh", f"{IMAGEM}:sha-abc1234")
    assert r.returncode == 0 and r.stdout.strip() == D1
    r = registro("digest.sh", f"{IMAGEM}:producao")
    assert r.returncode == 1 and "não existe" in r.stderr


def test_promover_cria_a_tag_e_registra_o_digest_anterior(registro):
    r = registro("promover-tag.sh", IMAGEM, D1, "homologacao")
    assert r.returncode == 0, r.stderr
    assert (registro.estado / "homologacao").read_text(encoding="utf-8").strip() == D1
    assert "anterior=\n" in registro.saida.read_text(encoding="utf-8")
    r = registro("promover-tag.sh", IMAGEM, D2, "homologacao")
    assert r.returncode == 0, r.stderr
    assert (registro.estado / "homologacao").read_text(encoding="utf-8").strip() == D2
    assert f"anterior={D1}\n" in registro.saida.read_text(encoding="utf-8")


@pytest.mark.parametrize("digest, ambiente", [("latest", "producao"), (D1, "qualquer")])
def test_promover_recusa_entradas_invalidas(registro, digest, ambiente):
    r = registro("promover-tag.sh", IMAGEM, digest, ambiente)
    assert r.returncode == 1
    assert not any(registro.estado.iterdir())


def test_conferir_aprova_quando_registro_e_imagem_local_coincidem(registro):
    (registro.estado / "producao").write_text(D1, encoding="utf-8")
    (registro.estado / "local-producao").write_text(f"sha256:{'9' * 64} {IMAGEM}@{D1}", encoding="utf-8")
    r = registro("conferir-digest.sh", IMAGEM, "producao", D1)
    assert r.returncode == 0, r.stderr


def test_conferir_aceita_o_identificador_do_containerd(registro):
    (registro.estado / "producao").write_text(D1, encoding="utf-8")
    (registro.estado / "local-producao").write_text(D1, encoding="utf-8")
    assert registro("conferir-digest.sh", IMAGEM, "producao", D1).returncode == 0


def test_conferir_reprova_tag_movida_no_registro(registro):
    (registro.estado / "producao").write_text(D2, encoding="utf-8")
    (registro.estado / "local-producao").write_text(f"{IMAGEM}@{D1}", encoding="utf-8")
    r = registro("conferir-digest.sh", IMAGEM, "producao", D1)
    assert r.returncode == 1 and "No registro" in r.stderr


def test_conferir_reprova_imagem_local_diferente(registro):
    (registro.estado / "producao").write_text(D1, encoding="utf-8")
    (registro.estado / "local-producao").write_text(f"sha256:{'9' * 64} {IMAGEM}@{D2}", encoding="utf-8")
    r = registro("conferir-digest.sh", IMAGEM, "producao", D1)
    assert r.returncode == 1 and "imagem local" in r.stderr
