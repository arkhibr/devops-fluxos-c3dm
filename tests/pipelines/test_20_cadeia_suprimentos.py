"""Testes do cenário 20: SBOM, varredura e atestação da imagem, conferidas antes de promover e implantar."""
import os
import re
import subprocess

import pytest

from workflows import RAIZ, carregar_workflow, passos

ARQUIVO_08 = "08-artefato.yml"
ARQUIVO_09 = "09-ambientes.yml"
SCRIPT = RAIZ / "cenarios" / "20-cadeia-de-suprimentos" / "verificar-atestacao.sh"
IMAGEM = "ghcr.io/arkhibr/devops-fluxos-c3dm-api"
DIGEST = "sha256:" + "1" * 64
SHA = "a" * 40
WORKFLOW_ASSINANTE = "arkhibr/devops-fluxos-c3dm/.github/workflows/08-artefato.yml"


def _indice(lista: list[dict], trecho: str) -> int:
    """Posição do primeiro passo cujo `uses` ou `run` contém o trecho."""
    for i, passo in enumerate(lista):
        if trecho in passo.get("uses", "") or trecho in passo.get("run", ""):
            return i
    raise AssertionError(f"nenhum passo contém {trecho}")


def _varredura(passo: dict):
    assert re.search(r"anchore/scan-action@[0-9a-f]{40}", passo["uses"])
    assert passo["with"]["severity-cutoff"] == "high"
    assert passo["with"]["fail-build"] is True
    assert passo["with"]["sbom"] == "sbom.spdx.json"


# Workflow 08: validação em pull request.

def test_pr_gera_sbom_e_reprova_vulnerabilidade_alta_sem_publicar():
    wf = carregar_workflow(ARQUIVO_08)
    lista = passos(wf, "validar-imagem")
    construir = lista[_indice(lista, "build-push-action")]
    assert construir["with"]["push"] is False and construir["with"]["load"] is True
    sbom = lista[_indice(lista, "anchore/sbom-action")]
    assert sbom["with"]["image"] == construir["with"]["tags"]
    assert sbom["with"]["format"] == "spdx-json"
    _varredura(lista[_indice(lista, "anchore/scan-action")])
    assert _indice(lista, "build-push-action") < _indice(lista, "anchore/sbom-action") < _indice(lista, "anchore/scan-action")
    assert "permissions" not in wf["jobs"]["validar-imagem"]
    assert not any("actions/attest" in p.get("uses", "") for p in lista)


# Workflow 08: publicação no main.

def test_publicacao_atesta_somente_depois_da_varredura():
    wf = carregar_workflow(ARQUIVO_08)
    lista = passos(wf, "publicar")
    ordem = [
        _indice(lista, "build-push-action"),
        _indice(lista, "anchore/sbom-action"),
        _indice(lista, "anchore/scan-action"),
    ]
    atestacoes = [i for i, p in enumerate(lista) if p.get("uses", "").startswith("actions/attest@")]
    assert len(atestacoes) == 2
    assert ordem == sorted(ordem) and ordem[-1] < min(atestacoes)
    _varredura(lista[ordem[2]])


def test_atestacoes_de_proveniencia_e_sbom_pelo_digest_publicado():
    wf = carregar_workflow(ARQUIVO_08)
    lista = passos(wf, "publicar")
    construir = lista[_indice(lista, "build-push-action")]
    assert construir["id"] == "construir"
    sbom = lista[_indice(lista, "anchore/sbom-action")]
    assert "@${{ steps.construir.outputs.digest }}" in sbom["with"]["image"]
    atestacoes = [p for p in lista if p.get("uses", "").startswith("actions/attest@")]
    for passo in atestacoes:
        assert re.search(r"actions/attest@[0-9a-f]{40}", passo["uses"])
        assert passo["with"]["subject-digest"] == "${{ steps.construir.outputs.digest }}"
        assert passo["with"]["subject-name"] == "${{ env.REGISTRO }}-${{ matrix.componente }}"
        assert passo["with"]["push-to-registry"] is True
    assert "sbom-path" not in atestacoes[0]["with"], "a primeira atestação é a de proveniência"
    assert atestacoes[1]["with"]["sbom-path"] == "sbom.spdx.json"
    permissoes = wf["jobs"]["publicar"]["permissions"]
    assert permissoes["id-token"] == "write" and permissoes["attestations"] == "write"


def test_artefatos_do_sbom_nao_colidem_na_matriz():
    wf = carregar_workflow(ARQUIVO_08)
    sbom = passos(wf, "publicar")[_indice(passos(wf, "publicar"), "anchore/sbom-action")]
    assert "${{ matrix.componente }}" in sbom["with"]["artifact-name"]


# Workflow 08: promoção manual e workflow 09: implantação.

def test_promocao_confere_a_atestacao_antes_de_mover_a_tag():
    wf = carregar_workflow(ARQUIVO_08)
    lista = passos(wf, "promover")
    verificar = _indice(lista, "verificar-atestacao.sh")
    criar = _indice(lista, "docker buildx imagetools create")
    assert verificar < criar
    assert "@${DIGEST_API}" in lista[criar]["run"] and "@${DIGEST_WEB}" in lista[criar]["run"]
    assert wf["jobs"]["promover"]["permissions"]["attestations"] == "read"
    assert "GH_TOKEN" in lista[verificar]["env"]
    assert "cenarios/20-cadeia-de-suprimentos/**" in wf["on"]["push"]["paths"]


def test_implantacao_confere_a_atestacao_antes_dos_ambientes():
    wf = carregar_workflow(ARQUIVO_09)
    lista = passos(wf, "preparar")
    verificar = _indice(lista, "verificar-atestacao.sh")
    assert _indice(lista, "digest.sh") < verificar
    passo = lista[verificar]
    assert passo["env"]["SHA"] == "${{ steps.resolver.outputs.sha }}"
    assert passo["env"]["DIGEST"] == "${{ steps.imagem.outputs.digest }}"
    assert wf["permissions"]["attestations"] == "read"
    for job in ("homologacao", "producao"):
        assert "preparar" in str(wf["jobs"][job]["needs"])


# Script de verificação, exercitado com um `gh` falso que registra as chamadas.

GH_FALSO = r"""#!/usr/bin/env bash
set -euo pipefail
echo "$*" >> "$CHAMADAS_GH"
for arg in "$@"; do
  if [ "$arg" = "$PREDICADO_REPROVADO" ]; then echo "verification failed" >&2; exit 1; fi
done
"""


@pytest.fixture
def gh(tmp_path):
    bin_ = tmp_path / "bin"
    bin_.mkdir()
    falso = bin_ / "gh"
    falso.write_text(GH_FALSO, encoding="utf-8")
    falso.chmod(0o755)
    chamadas = tmp_path / "chamadas"
    chamadas.write_text("", encoding="utf-8")

    def rodar(*args, reprovar=""):
        env = {**os.environ, "PATH": f"{bin_}:{os.environ['PATH']}", "CHAMADAS_GH": str(chamadas),
               "PREDICADO_REPROVADO": reprovar or "nenhum"}
        return subprocess.run([str(SCRIPT), *args], env=env, capture_output=True, text=True)

    rodar.chamadas = lambda: [c for c in chamadas.read_text(encoding="utf-8").splitlines() if c]
    return rodar


def test_script_e_executavel():
    assert os.access(SCRIPT, os.X_OK)


def test_confere_proveniencia_e_sbom_do_workflow_08_no_main(gh):
    r = gh(IMAGEM, DIGEST, SHA)
    assert r.returncode == 0, r.stderr
    chamadas = gh.chamadas()
    assert len(chamadas) == 2
    for chamada in chamadas:
        assert chamada.startswith(f"attestation verify oci://{IMAGEM}@{DIGEST} ")
        assert f"--signer-workflow {WORKFLOW_ASSINANTE}" in chamada
        assert "--source-ref refs/heads/main" in chamada
        assert f"--source-digest {SHA}" in chamada
        assert "--deny-self-hosted-runners" in chamada
    assert "--predicate-type https://slsa.dev/provenance/v1" in chamadas[0]
    assert "--predicate-type https://spdx.dev/Document/v2.3" in chamadas[1]


@pytest.mark.parametrize("reprovado, nome", [
    ("https://slsa.dev/provenance/v1", "proveniencia"),
    ("https://spdx.dev/Document/v2.3", "sbom"),
])
def test_reprova_quando_falta_uma_atestacao(gh, reprovado, nome):
    r = gh(IMAGEM, DIGEST, SHA, reprovar=reprovado)
    assert r.returncode == 1
    assert f"atestação de {nome}" in r.stderr


@pytest.mark.parametrize("digest, sha", [
    ("latest", SHA),
    ("sha256:abc", SHA),
    (DIGEST, "abc1234"),
    (DIGEST, "Z" * 40),
])
def test_recusa_entradas_invalidas_sem_consultar_o_github(gh, digest, sha):
    r = gh(IMAGEM, digest, sha)
    assert r.returncode == 1
    assert gh.chamadas() == []


def test_exige_os_tres_argumentos(gh):
    assert gh(IMAGEM, DIGEST).returncode == 2
