"""Testes do cenário 09: ambientes com variáveis e segredos."""
import re

from workflows import RAIZ, carregar_workflow, jobs, passos

ARQUIVO = "09-ambientes.yml"
AMBIENTES = ("homologacao", "producao")


def _run(job: str) -> str:
    return "\n".join(p.get("run", "") for p in passos(carregar_workflow(ARQUIVO), job))


def test_09_producao_depende_de_homologacao():
    wf = carregar_workflow(ARQUIVO)
    assert set(jobs(wf)) == {"preparar", *AMBIENTES}
    assert "homologacao" in wf["jobs"]["producao"]["needs"]
    assert wf["jobs"]["homologacao"]["needs"] == "preparar"
    for nome in AMBIENTES:
        assert wf["jobs"][nome]["environment"] == nome
        assert wf["jobs"][nome]["concurrency"] == {
            "group": f"implantacao-{nome}",
            "cancel-in-progress": False,
        }


def test_09_segredo_nao_aparece_em_echo():
    wf = carregar_workflow(ARQUIVO)
    for nome in jobs(wf):
        for passo in passos(wf, nome):
            assert "secrets." not in passo.get("run", ""), f"{nome}: segredo interpolado em run"
            assert "${{" not in passo.get("run", ""), f"{nome}: expressão interpolada em run"
            for linha in passo.get("run", "").splitlines():
                assert not (re.search(r"\becho\b", linha) and "TOKEN_DEMONSTRACAO" in linha)
    for nome in AMBIENTES:
        env = "".join(str(p.get("env", "")) for p in passos(wf, nome))
        assert "secrets.TOKEN_DEMONSTRACAO" in env


def test_09_smoke_confere_ambiente():
    wf = carregar_workflow(ARQUIVO)
    for nome in AMBIENTES:
        lista = passos(wf, nome)
        smoke = [p for p in lista if "/api/v1/versao" in p.get("run", "")]
        assert smoke, f"{nome}: sem teste de fumaça"
        assert "vars.APP_ENV" in str(smoke[0]["env"])
        assert ".ambiente" in smoke[0]["run"] and ".versao" in smoke[0]["run"]
        assert "docker compose" in smoke[0]["run"] and "logs" in smoke[0]["run"]
        limpeza = lista[-1]
        assert limpeza["if"] == "always()" and "docker compose" in limpeza["run"] and "down -v" in limpeza["run"]


def test_09_gatilhos_e_permissoes():
    wf = carregar_workflow(ARQUIVO)
    assert wf["permissions"] == {"contents": "read", "packages": "read", "attestations": "read"}
    assert wf["on"]["workflow_run"]["workflows"] == ["08 Artefato único"]
    assert wf["on"]["workflow_run"]["branches"] == ["main"]
    assert wf["on"]["workflow_dispatch"]["inputs"]["sha"]["required"] is True
    guarda = wf["jobs"]["preparar"]["if"]
    assert "workflow_run.conclusion == 'success'" in guarda
    assert "pull_request" not in wf["on"]


def test_09_entradas_validadas_por_env():
    wf = carregar_workflow(ARQUIVO)
    validacao = [p for p in passos(wf, "preparar") if "[0-9a-f]{7,40}" in p.get("run", "")]
    assert validacao and "inputs.sha" in str(validacao[0]["env"])
    assert "cenarios/08-artefato-unico/digest.sh" in _run("preparar")
    assert wf["jobs"]["preparar"]["outputs"]["digest"] == "${{ steps.imagem.outputs.digest }}"


def test_09_implanta_pela_tag_do_ambiente():
    compose = (RAIZ / "cenarios" / "09-ambientes" / "compose.yml").read_text(encoding="utf-8")
    assert "devops-fluxos-c3dm-api:${TAG_AMBIENTE:?" in compose
    assert "sha-" not in compose
    assert "pull_policy: always" in compose
    wf = carregar_workflow(ARQUIVO)
    for nome in AMBIENTES:
        definicao = wf["jobs"][nome]
        assert definicao["env"]["TAG_AMBIENTE"] == nome
        assert definicao["permissions"] == {"contents": "read", "packages": "write"}


def test_09_promove_antes_de_subir_e_confere_o_digest_depois():
    wf = carregar_workflow(ARQUIVO)
    for nome in AMBIENTES:
        lista = passos(wf, nome)
        runs = [p.get("run", "") for p in lista]
        promocao = next(i for i, r in enumerate(runs) if "promover-tag.sh" in r and "$DIGEST" in r)
        subida = next(i for i, r in enumerate(runs) if "up -d" in r)
        conferencia = next(i for i, r in enumerate(runs) if "conferir-digest.sh" in r)
        assert promocao < subida < conferencia
        assert lista[promocao]["id"] == "promover"
        assert 'sha-${SHA7}' in runs[conferencia] and "$TAG_AMBIENTE" in runs[conferencia]


def test_09_producao_usa_o_digest_aprovado_em_homologacao():
    wf = carregar_workflow(ARQUIVO)
    assert wf["jobs"]["homologacao"]["env"]["DIGEST"] == "${{ needs.preparar.outputs.digest }}"
    assert wf["jobs"]["homologacao"]["outputs"]["digest"] == "${{ env.DIGEST }}"
    assert wf["jobs"]["producao"]["env"]["DIGEST"] == "${{ needs.homologacao.outputs.digest }}"


def test_09_tag_volta_ao_digest_anterior_em_falha():
    wf = carregar_workflow(ARQUIVO)
    for nome in AMBIENTES:
        lista = passos(wf, nome)
        reversao = [p for p in lista if str(p.get("if", "")).startswith("failure()")]
        assert len(reversao) == 1
        assert "steps.promover.outcome == 'success'" in reversao[0]["if"]
        assert "steps.promover.outputs.anterior" in str(reversao[0]["env"])
        assert "promover-tag.sh" in reversao[0]["run"] and "$ANTERIOR" in reversao[0]["run"]
        assert lista.index(reversao[0]) == len(lista) - 2
