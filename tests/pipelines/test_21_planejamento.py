"""Testes do cenário 21: falha da esteira na main abre, atualiza e fecha uma issue única por workflow."""
import importlib.util
import json
import sys

import pytest

from workflows import PASTA_ACOES, RAIZ, carregar_acao, carregar_workflow, listar_workflows, passos


def _carregar(nome, caminho):
    spec = importlib.util.spec_from_file_location(nome, caminho)
    modulo = importlib.util.module_from_spec(spec)
    sys.modules[nome] = modulo  # dataclasses consulta o módulo durante a carga
    spec.loader.exec_module(modulo)
    return modulo


iu = _carregar("issue_unica", PASTA_ACOES / "issue-unica" / "issue_unica.py")
fe = _carregar("falha_esteira", RAIZ / "cenarios" / "21-planejamento-continuo" / "falha_esteira.py")

WORKFLOW = "21-planejamento.yml"
ACAO = PASTA_ACOES / "issue-unica" / "action.yml"


class GhEmMemoria(iu.GitHub):
    """A classe real de issue_unica com a CLI gh trocada por um repositório de issues em memória.

    Assim o teste cobre também os argumentos passados ao gh e o filtro pela chave no corpo.
    """

    def __init__(self, rotulo, chave="", repositorio=None):
        super().__init__(rotulo, chave)
        self.repo = repositorio if repositorio is not None else {"issues": {}, "rotulos": set()}

    @property
    def issues(self):
        return self.repo["issues"]

    def _gh(self, *args, entrada=None):
        if args[:2] == ("label", "create"):
            self.repo["rotulos"].add(args[2])
            return ""
        comando, valores = args[:2], dict(zip(args[2::2], args[3::2]))
        if comando == ("issue", "list"):
            assert valores["--state"] == "open"
            return json.dumps([{"number": n, "body": i["corpo"]} for n, i in self.issues.items()
                               if i["aberta"] and valores["--label"] in i["rotulos"]])
        if comando == ("issue", "create"):
            numero = max(self.issues, default=0) + 1
            self.issues[numero] = {"titulo": valores["--title"], "corpo": entrada, "aberta": True,
                                   "rotulos": {valores["--label"]}, "comentarios": []}
            return f"https://github.com/org/repo/issues/{numero}\n"
        numero = int(args[2])
        if comando == ("issue", "edit"):
            self.issues[numero].update(titulo=args[args.index("--title") + 1], corpo=entrada)
        elif comando == ("issue", "close"):
            self.issues[numero]["aberta"] = False
            self.issues[numero]["comentarios"].append(args[args.index("--comment") + 1])
        return ""

    def abertas_no_repo(self):
        return sorted(n for n, i in self.issues.items() if i["aberta"])


# Composite action issue-unica: o mecanismo comum aos cenários 01 e 21.

def test_decidir_converge_para_uma_issue():
    assert iu.decidir(True, []).acao == "criar"
    d = iu.decidir(True, [9, 4, 7])
    assert (d.acao, d.numero, d.fechar) == ("atualizar", 4, [7, 9])
    assert iu.decidir(False, []).acao == "nada"
    d = iu.decidir(False, [5, 3])
    assert (d.acao, d.fechar) == ("fechar", [3, 5])


def test_convergir_repetido_nao_duplica():
    gh = GhEmMemoria("falha-esteira", "03 API .NET")
    for _ in range(3):
        decisao, numero = iu.convergir(gh, True, "Falha na esteira: 03 API .NET", "texto")
    assert decisao.acao == "atualizar" and numero == 1
    assert gh.abertas_no_repo() == [1] and len(gh.issues) == 1
    assert "falha-esteira" in gh.repo["rotulos"]
    assert gh.issues[1]["corpo"].rstrip().endswith("<!-- issue-unica: 03 API .NET -->")

    decisao, numero = iu.convergir(gh, False, motivo="passou")
    assert (decisao.acao, numero) == ("fechar", None)
    assert gh.abertas_no_repo() == [] and gh.issues[1]["comentarios"] == ["passou"]
    assert iu.convergir(gh, False)[0].acao == "nada"


def test_chave_separa_issues_do_mesmo_rotulo():
    repo = {"issues": {}, "rotulos": set()}
    api = GhEmMemoria("falha-esteira", "03 API .NET", repo)
    web = GhEmMemoria("falha-esteira", "04 Aplicação web React", repo)
    iu.convergir(api, True, "api", "x")
    iu.convergir(web, True, "web", "y")
    assert (api.abertas(), web.abertas()) == ([1], [2])
    iu.convergir(api, False, motivo="ok")
    assert api.abertas() == [] and web.abertas() == [2]


def test_chave_nao_confunde_prefixo():
    repo = {"issues": {}, "rotulos": set()}
    iu.convergir(GhEmMemoria("r", "09 Ambientes", repo), True, "t", "x")
    assert GhEmMemoria("r", "09", repo).abertas() == []


def test_consolida_duplicadas_na_mais_antiga():
    gh = GhEmMemoria("falha-esteira", "Portal")
    for _ in range(2):
        numero = max(gh.issues, default=0) + 1
        gh.issues[numero] = {"titulo": "manual", "corpo": iu.com_marcador("x", "Portal"), "aberta": True,
                             "rotulos": {"falha-esteira"}, "comentarios": []}
    iu.convergir(gh, True, "t", "novo")
    assert gh.abertas_no_repo() == [1]
    assert gh.issues[2]["comentarios"] == ["Duplicada de #1."]


def test_main_da_action_le_o_corpo_e_grava_saidas(tmp_path, monkeypatch):
    corpo = tmp_path / "corpo.md"
    corpo.write_text("detalhes", encoding="utf-8")
    saida = tmp_path / "saida"
    monkeypatch.setenv("GITHUB_OUTPUT", str(saida))
    repo = {"issues": {}, "rotulos": set()}
    monkeypatch.setattr(iu, "GitHub", lambda rotulo, chave, cor, descricao: GhEmMemoria(rotulo, chave, repo))
    iu.main(["--rotulo", "falha-esteira", "--chave", "Portal", "--estado", "aberta",
             "--titulo", "Falha", "--corpo-arquivo", str(corpo)])
    assert saida.read_text(encoding="utf-8") == "acao=criar\nnumero=1\n"
    assert repo["issues"][1]["corpo"].startswith("detalhes")
    with pytest.raises(SystemExit):
        iu.main(["--rotulo", "x", "--estado", "aberta"])


def test_action_passa_entradas_por_variaveis_de_ambiente():
    acao = carregar_acao(ACAO)
    assert acao["runs"]["using"] == "composite"
    assert all(cfg.get("description") for cfg in acao["inputs"].values())
    assert acao["inputs"]["token"]["default"] == "${{ github.token }}"
    (passo,) = acao["runs"]["steps"]
    assert "issue_unica.py" in passo["run"] and "$GITHUB_ACTION_PATH" in passo["run"]
    assert "${{" not in passo["run"], "entradas interpoladas no comando viram código no shell"
    assert {"GH_TOKEN", "ROTULO", "CHAVE", "ESTADO", "TITULO", "CORPO"} <= set(passo["env"])
    assert set(acao["outputs"]) == {"acao", "numero"}


def test_cenario_01_usa_o_mesmo_mecanismo():
    texto = (RAIZ / "cenarios" / "01-versionamento-semantico" / "release_pendente.py").read_text(encoding="utf-8")
    assert "import issue_unica" in texto
    assert "def aplicar" not in texto and "subprocess.run([\"gh\"" not in texto


# Regras do cenário 21.

@pytest.mark.parametrize("conclusao, esperado", [
    ("failure", "aberta"), ("timed_out", "aberta"), ("startup_failure", "aberta"),
    ("success", "fechada"),
    ("cancelled", ""), ("skipped", ""), ("neutral", ""), ("action_required", ""),
])
def test_estado_desejado_pela_conclusao(conclusao, esperado):
    assert fe.estado_desejado(conclusao) == esperado


def test_execucao_antiga_nao_reabre_depois_de_uma_nova_concluida():
    recentes = [
        {"databaseId": 30, "conclusion": "success", "event": "push"},
        {"databaseId": 20, "conclusion": "failure", "event": "push"},
    ]
    assert fe.obsoleta(20, recentes)
    assert not fe.obsoleta(30, recentes)
    # Execuções mais novas sem resultado (canceladas, em andamento) ou de pull request não contam.
    assert not fe.obsoleta(20, [{"databaseId": 40, "conclusion": "cancelled", "event": "push"},
                                {"databaseId": 41, "conclusion": None, "event": "push"},
                                {"databaseId": 42, "conclusion": "success", "event": "pull_request"}])


def test_etapas_com_falha():
    jobs = [
        {"name": "pytest", "conclusion": "failure", "url": "u1",
         "steps": [{"name": "checkout", "conclusion": "success"}, {"name": "pytest", "conclusion": "failure"}]},
        {"name": "yamllint", "conclusion": "success", "url": "u2", "steps": []},
        {"name": "build", "conclusion": "timed_out", "url": "u3", "steps": []},
    ]
    assert fe.etapas_com_falha(jobs) == [("pytest", "pytest", "u1"), ("build", "", "u3")]


def test_trecho_log_limpa_prefixos_e_corta_o_final():
    linhas = [f"pytest\tRun pytest\t2026-12-01T10:00:{i:02d}.1234567Z \x1b[31mlinha {i}\x1b[0m" for i in range(40)]
    linhas.append("pytest\tRun pytest\t2026-12-01T10:00:59.0000000Z ```")
    trecho = fe.trecho_log("\n".join(linhas), limite=3)
    assert trecho.splitlines() == ["linha 38", "linha 39", "'''"]


def test_corpo_traz_execucao_commit_etapa_e_log():
    texto = fe.corpo("03 API .NET", "failure", "https://run/1", "a" * 40, "org/repo",
                     [("ci", "Testar", "https://job/1")], "erro CS1002")
    assert "https://run/1" in texto
    assert "[`aaaaaaa`](https://github.com/org/repo/commit/" in texto
    assert "**ci**, passo *Testar* ([job](https://job/1))" in texto
    assert "```text\nerro CS1002\n```" in texto
    assert "O GitHub não informou" in fe.corpo("x", "startup_failure", "u", "b" * 40, "", [], "")


def test_main_falha_gera_corpo_e_saidas(tmp_path, monkeypatch):
    respostas = {
        "list": json.dumps([{"databaseId": 7, "conclusion": "failure", "event": "push"}]),
        "view": json.dumps({"jobs": [{"name": "ci", "conclusion": "failure", "url": "j", "steps": []}]}),
    }

    def gh(*args):
        if "--log-failed" in args:
            raise fe.subprocess.CalledProcessError(1, "gh")  # log expirado não impede a issue
        return respostas[args[1]]

    monkeypatch.setattr(fe, "_gh", gh)
    saida = tmp_path / "saida"
    for chave, valor in {"WORKFLOW": "Portal", "WORKFLOW_ID": "9", "RUN_ID": "7", "CONCLUSAO": "failure",
                         "URL": "https://run/7", "SHA": "c" * 40, "GITHUB_OUTPUT": str(saida)}.items():
        monkeypatch.setenv(chave, valor)
    corpo = tmp_path / "corpo.md"
    fe.main(["--saida", str(corpo)])
    assert "estado=aberta\ntitulo=Falha na esteira: Portal\n" in saida.read_text(encoding="utf-8")
    assert "(o log não estava disponível)" in corpo.read_text(encoding="utf-8")


def test_ciclo_falha_falha_sucesso_mantem_uma_issue():
    """Ponta a ponta das regras: duas falhas seguidas e um sucesso, sem duplicar a issue."""
    gh = GhEmMemoria(fe.ROTULO, "03 API .NET")
    for run, conclusao in ((1, "failure"), (2, "failure"), (3, "success")):
        estado = fe.estado_desejado(conclusao)
        texto = fe.corpo("03 API .NET", conclusao, f"https://run/{run}", "d" * 40, "", [], "") if estado == "aberta" else ""
        iu.convergir(gh, estado == "aberta", fe.titulo("03 API .NET"), texto,
                     fe.comentario_fechamento(f"https://run/{run}", "d" * 40))
    assert len(gh.issues) == 1 and gh.abertas_no_repo() == []
    assert "https://run/2" in gh.issues[1]["corpo"]
    assert gh.issues[1]["comentarios"] == ["A execução https://run/3 passou no commit ddddddd. Fechada automaticamente."]


# Estrutura do workflow 21.

def _roda_em_push_na_main(wf):
    push = (wf.get("on") or {}).get("push") if isinstance(wf.get("on"), dict) else None
    return isinstance(push, dict) and "main" in (push.get("branches") or [])


def test_monitora_todo_workflow_que_roda_na_main():
    monitorados = set(carregar_workflow(WORKFLOW)["on"]["workflow_run"]["workflows"])
    nomes = {carregar_workflow(c.name)["name"] for c in listar_workflows()}
    assert monitorados <= nomes, f"nomes que não existem: {monitorados - nomes}"
    na_main = {carregar_workflow(c.name)["name"] for c in listar_workflows()
               if _roda_em_push_na_main(carregar_workflow(c.name))}
    assert na_main <= monitorados, f"workflows da main fora do monitoramento: {na_main - monitorados}"
    assert {"09 Ambientes", "13 Métricas"} <= monitorados


def test_gatilho_permissoes_e_concorrencia():
    wf = carregar_workflow(WORKFLOW)
    gatilho = wf["on"]["workflow_run"]
    assert gatilho["types"] == ["completed"] and gatilho["branches"] == ["main"]
    assert set(wf["on"]) == {"workflow_run"}
    assert wf["permissions"] == {"contents": "read", "actions": "read", "issues": "write"}
    assert "workflow_run.workflow_id" in wf["concurrency"]["group"]
    assert wf["concurrency"]["cancel-in-progress"] is False


def test_ignora_pull_request_e_forks():
    condicao = carregar_workflow(WORKFLOW)["jobs"]["backlog"]["if"]
    assert "github.event.workflow_run.event != 'pull_request'" in condicao
    assert "head_repository.full_name == github.repository" in condicao
    assert "||" not in condicao


def test_passos_descrevem_e_delegam_a_issue_para_a_action():
    lista = passos(carregar_workflow(WORKFLOW), "backlog")
    descricao = next(p for p in lista if p.get("id") == "descricao")
    assert "falha_esteira.py" in descricao["run"] and "${{" not in descricao["run"]
    issue = next(p for p in lista if p.get("id") == "issue")
    assert issue["uses"] == "./.github/actions/issue-unica"
    assert issue["if"] == "steps.descricao.outputs.estado != ''"
    assert issue["with"]["rotulo"] == fe.ROTULO
    assert issue["with"]["chave"] == "${{ github.event.workflow_run.name }}"
    assert lista.index(descricao) < lista.index(issue)
