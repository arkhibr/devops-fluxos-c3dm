"""Testes do cenário 01: títulos convencionais, release-please e tag móvel de versão maior."""
import importlib.util
import json
import re
import subprocess
import sys

import pytest

from workflows import RAIZ, carregar_workflow, passos

TIPOS = {"feat", "fix", "docs", "chore", "ci", "test", "refactor"}


def test_titulo_pr_valida_tipos():
    wf = carregar_workflow("01-titulo-pr.yml")
    passo = next(p for p in passos(wf, "titulo") if "amannn/action-semantic-pull-request" in p.get("uses", ""))
    assert set(passo["with"]["types"].split()) == TIPOS
    assert wf["permissions"] == {"pull-requests": "read"}


def test_release_please_pacote_unico():
    config = json.loads((RAIZ / "release-please-config.json").read_text(encoding="utf-8"))
    assert list(config["packages"]) == ["."]
    assert config["packages"]["."]["release-type"] == "simple"
    assert "release-as" not in config["packages"]["."]
    assert config["include-v-in-tag"] is True
    manifesto = json.loads((RAIZ / ".release-please-manifest.json").read_text(encoding="utf-8"))
    assert list(manifesto) == ["."]


def _versoes_do_changelog():
    """Versões das entradas do CHANGELOG.md na ordem do arquivo, da mais recente para a mais antiga."""
    texto = (RAIZ / "CHANGELOG.md").read_text(encoding="utf-8")
    return re.findall(r"^## \[?(\d+\.\d+\.\d+)\]?", texto, flags=re.MULTILINE)


def test_versao_coerente_entre_version_txt_manifesto_e_changelog():
    """A publicação manual altera os três arquivos à mão; este teste impede que eles divirjam."""
    versao = (RAIZ / "version.txt").read_text(encoding="utf-8").strip()
    manifesto = json.loads((RAIZ / ".release-please-manifest.json").read_text(encoding="utf-8"))
    versoes = _versoes_do_changelog()
    assert versoes, "CHANGELOG.md sem nenhuma entrada de versão"
    assert versao == manifesto["."] == versoes[0], (
        f"version.txt={versao}, manifesto={manifesto['.']}, última entrada do CHANGELOG.md={versoes[0]}")


def test_changelog_em_ordem_decrescente_e_sem_repeticao():
    versoes = [tuple(map(int, v.split("."))) for v in _versoes_do_changelog()]
    assert versoes == sorted(set(versoes), reverse=True)
    assert {(1, 0, 0), (1, 0, 1)} <= set(versoes)


def test_release_roda_somente_em_push_na_main():
    wf = carregar_workflow("01-release.yml")
    assert set(wf["on"]) == {"push"}
    assert wf["on"]["push"]["branches"] == ["main"]
    assert {"contents": "write", "pull-requests": "write", "issues": "write", "actions": "write"} == wf["permissions"]
    comandos = "\n".join(p.get("run", "") for p in passos(wf, "release-please"))
    assert "gh workflow run 01-tag-principal.yml" in comandos
    guarda = next(p for p in passos(wf, "release-please") if "gh workflow run" in p.get("run", ""))["if"]
    assert "release_created" in guarda


def test_tag_principal_dispara_em_release():
    wf = carregar_workflow("01-tag-principal.yml")
    assert wf["on"]["release"]["types"] == ["published"]
    assert "workflow_dispatch" in wf["on"]
    assert wf["permissions"] == {"contents": "write"}
    comandos = "\n".join(p.get("run", "") for p in passos(wf, "tag-principal"))
    assert "GITHUB_REF_NAME%%.*" in comandos
    assert comandos.index('git tag -f "$principal"') < comandos.index('git push -f origin "refs/tags/$principal"')
    assert "=~ ^v[0-9]+\\." in comandos and "exit 1" in comandos


def test_release_tolera_somente_a_falha_conhecida_de_politica_da_organizacao():
    lista = passos(carregar_workflow("01-release.yml"), "release-please")
    release = next(p for p in lista if p.get("id") == "release")
    assert release["continue-on-error"] is True
    posterior = lista[lista.index(release) + 1]
    assert "steps.release.outcome == 'failure'" in posterior["if"]
    assert "PR_PELO_ACTIONS_BLOQUEADO" in posterior["env"]["PR_BLOQUEADO"]
    assert "::warning" in posterior["run"]
    assert "exit 1" in posterior["run"]


# Release pendente: torna visível a versão a publicar quando o pull request de release é bloqueado.

CAMINHO_SCRIPT = RAIZ / "cenarios" / "01-versionamento-semantico" / "release_pendente.py"
_spec = importlib.util.spec_from_file_location("release_pendente", CAMINHO_SCRIPT)
rp = importlib.util.module_from_spec(_spec)
sys.modules["release_pendente"] = rp  # dataclasses consulta o módulo durante a carga
_spec.loader.exec_module(rp)

CONDICAO_BLOQUEIO = "steps.release.outcome == 'failure' && vars.PR_PELO_ACTIONS_BLOQUEADO == 'true'"


class GitHubEmMemoria:
    """Substitui a CLI gh: guarda as issues com o rótulo release-pendente e registra as chamadas."""

    def __init__(self, abertas=None):
        self.issues = {n: {"titulo": "manual", "corpo": "", "aberta": True} for n in (abertas or [])}
        self.chamadas = []
        self.rotulo_criado = False

    def garantir_rotulo(self):
        self.rotulo_criado = True

    def abertas(self):
        return [n for n, i in self.issues.items() if i["aberta"]]

    def criar(self, titulo, corpo):
        numero = max(self.issues, default=0) + 1
        self.issues[numero] = {"titulo": titulo, "corpo": corpo, "aberta": True}
        self.chamadas.append(("criar", numero))

    def atualizar(self, numero, titulo, corpo):
        self.issues[numero].update(titulo=titulo, corpo=corpo)
        self.chamadas.append(("atualizar", numero))

    def fechar(self, numero, comentario):
        self.issues[numero].update(aberta=False, comentario=comentario)
        self.chamadas.append(("fechar", numero))


def _c(assunto, corpo="", sha="a" * 40):
    return rp.Commit(sha, assunto, corpo)


@pytest.mark.parametrize("assunto, corpo, esperado", [
    ("fix(web): corrige a leitura", "", "1.0.2"),
    ("feat(api): expõe a versão", "", "1.1.0"),
    ("feat(api)!: remove o campo", "", "2.0.0"),
    ("fix: ajusta", "BREAKING CHANGE: muda o contrato", "2.0.0"),
])
def test_versao_sugerida_pelo_maior_nivel(assunto, corpo, esperado):
    commits = [_c("docs: texto"), _c(assunto, corpo), _c("fix: outro")]
    assert rp.sugerir_versao("1.0.1", commits) == esperado


def test_commits_que_nao_geram_versao_nao_abrem_pendencia():
    commits = [_c(f"{tipo}: x") for tipo in ("docs", "chore", "ci", "test", "refactor")] + [_c("Merge branch x")]
    assert rp.sugerir_versao("1.0.1", commits) is None
    assert rp.decidir(None, []).acao == "nada"


def test_decidir_converge_para_uma_issue():
    assert rp.decidir("1.1.0", []).acao == "criar"
    d = rp.decidir("1.1.0", [9, 4, 7])
    assert (d.acao, d.numero, d.fechar) == ("atualizar", 4, [7, 9])
    d = rp.decidir(None, [5, 3])
    assert (d.acao, d.fechar) == ("fechar", [3, 5])


def test_cria_atualiza_e_fecha_sem_duplicar():
    gh = GitHubEmMemoria()
    commits = [_c("fix: corrige", sha="1" * 40)]

    rp.conciliar(gh, "1.0.1", commits)
    assert gh.chamadas == [("criar", 1)] and gh.rotulo_criado
    assert gh.issues[1]["titulo"] == "Release pendente: v1.0.2 aguarda publicação"

    commits.append(_c("feat: novidade", sha="2" * 40))
    rp.conciliar(gh, "1.0.1", commits)
    rp.conciliar(gh, "1.0.1", commits)
    assert gh.abertas() == [1]
    assert gh.chamadas[1:] == [("atualizar", 1), ("atualizar", 1)]
    assert "v1.1.0" in gh.issues[1]["titulo"] and "`2222222`" in gh.issues[1]["corpo"]

    rp.publicada(gh, "v1.1.0")
    assert gh.abertas() == [] and "v1.1.0 foi publicada" in gh.issues[1]["comentario"]
    assert len(gh.issues) == 1


def test_consolida_issues_duplicadas_na_mais_antiga():
    gh = GitHubEmMemoria(abertas=[3, 8])
    rp.conciliar(gh, "1.0.1", [_c("fix: x")])
    assert gh.abertas() == [3]
    assert gh.issues[8]["comentario"] == "Duplicada de #3."


def test_sem_commits_de_release_fecha_pendencia_antiga():
    gh = GitHubEmMemoria(abertas=[2])
    rp.conciliar(gh, "1.0.2", [_c("docs: x")])
    assert gh.abertas() == [] and not gh.rotulo_criado


def test_corpo_traz_versao_commits_e_comandos_de_publicacao():
    texto = rp.corpo("1.0.1", "1.1.0", [_c("feat: novidade", sha="b" * 40)], "org/repo")
    assert "`v1.0.1`" in texto and "`v1.1.0`" in texto
    assert "[`bbbbbbb`](https://github.com/org/repo/commit/" in texto
    assert rp.comandos_publicacao("1.1.0") in texto
    assert "gh release create v1.1.0" in texto and "chore(main): release 1.1.0" in texto


def test_readme_traz_os_mesmos_comandos_de_publicacao_do_script():
    """O README do cenário documenta o procedimento oficial; ele não pode divergir do que a issue mostra."""
    readme = (RAIZ / "cenarios/01-versionamento-semantico/README.md").read_text(encoding="utf-8")
    faltando = [linha for linha in rp.comandos_publicacao("X.Y.Z").splitlines() if linha not in readme]
    assert not faltando, f"Linhas de comandos_publicacao ausentes do README do cenário 01: {faltando}"
    assert "git ls-remote --tags origin vX.Y.Z v1" in readme


def test_ler_estado_git_parte_da_ultima_tag(tmp_path, monkeypatch):
    def git(*args):
        subprocess.run(["git", *args], cwd=tmp_path, check=True, capture_output=True)
    git("init", "-q")
    git("config", "user.email", "t@t")
    git("config", "user.name", "t")
    git("commit", "-q", "--allow-empty", "-m", "feat: primeira")
    git("tag", "v1.0.1")
    git("tag", "v1")
    git("commit", "-q", "--allow-empty", "-m", "fix: depois", "-m", "corpo")
    monkeypatch.chdir(tmp_path)
    atual, commits = rp.ler_estado_git()
    assert atual == "1.0.1"
    assert [(c.assunto, c.corpo.strip()) for c in commits] == [("fix: depois", "corpo")]


def test_release_publica_a_pendencia_somente_com_o_bloqueio_conhecido():
    lista = passos(carregar_workflow("01-release.yml"), "release-please")
    checkout = next(p for p in lista if "actions/checkout" in p.get("uses", ""))
    assert checkout["with"]["fetch-depth"] == 0
    assert checkout["if"] == CONDICAO_BLOQUEIO
    passo = next(p for p in lista if "release_pendente.py conciliar" in p.get("run", ""))
    assert passo["if"] == CONDICAO_BLOQUEIO
    assert {"GH_TOKEN", "GH_REPO"} <= set(passo["env"])
    assert "continue-on-error" not in passo
    assert lista.index(checkout) < lista.index(passo)


def test_tag_principal_fecha_a_pendencia_com_a_concorrencia_do_release():
    wf = carregar_workflow("01-tag-principal.yml")
    job = wf["jobs"]["release-pendente"]
    assert job["permissions"] == {"contents": "read", "issues": "write"}
    assert job["concurrency"] == carregar_workflow("01-release.yml")["concurrency"]
    assert "refs/tags/v" in job["if"]
    comandos = "\n".join(p.get("run", "") for p in job["steps"])
    assert 'release_pendente.py publicada --tag "$GITHUB_REF_NAME"' in comandos
