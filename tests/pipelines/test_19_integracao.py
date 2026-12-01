"""Testes do cenário 19: testes de integração e ponta a ponta contra a API e a web em execução."""
import json
import re

import yaml

from workflows import RAIZ, carregar_workflow, passos

ARQUIVO = "19-integracao.yml"
PASTA = RAIZ / "cenarios" / "19-integracao-ponta-a-ponta"
API = RAIZ / "apps" / "api"
WEB = RAIZ / "apps" / "web"


def _compose() -> dict:
    return yaml.safe_load((PASTA / "compose.yml").read_text(encoding="utf-8"))


def _indice(lista: list[dict], trecho: str) -> int:
    return next(i for i, p in enumerate(lista) if trecho in p.get("run", ""))


def test_gatilhos_cobrem_api_web_e_cenario():
    gatilhos = carregar_workflow(ARQUIVO)["on"]
    for evento in ("pull_request", "push"):
        caminhos = gatilhos[evento]["paths"]
        for caminho in ("apps/api/**", "apps/web/**", "cenarios/19-integracao-ponta-a-ponta/**",
                        f".github/workflows/{ARQUIVO}"):
            assert caminho in caminhos, f"{evento} não observa {caminho}"
    assert gatilhos["push"]["branches"] == ["main"]


def test_permissoes_e_jobs():
    wf = carregar_workflow(ARQUIVO)
    assert wf["permissions"] == {"contents": "read"}
    assert set(wf["jobs"]) == {"integracao-e2e", "e2e-deve-reprovar"}
    assert wf["env"]["COMPOSE_FILE"] == "cenarios/19-integracao-ponta-a-ponta/compose.yml"
    assert wf["env"]["APP_VERSION"] == wf["env"]["VERSAO_ESPERADA"] == "${{ github.sha }}"


def test_compose_constroi_do_commit_e_usa_o_nome_do_proxy():
    servicos = _compose()["services"]
    assert set(servicos) == {"api", "web"}
    assert servicos["api"]["build"] == "../../apps/api"
    assert servicos["web"]["build"] == "../../apps/web"
    assert "image" not in servicos["api"] and "image" not in servicos["web"]
    nginx = (WEB / "nginx.conf").read_text(encoding="utf-8")
    assert "proxy_pass http://api:8080;" in nginx, "o serviço do compose precisa se chamar api"
    for servico in servicos.values():
        assert all(p.startswith("127.0.0.1:") for p in servico["ports"])
    assert servicos["api"]["environment"]["APP_VERSION"] == "${APP_VERSION:-integracao}"


def test_job_principal_espera_e_roda_as_duas_suites():
    lista = passos(carregar_workflow(ARQUIVO), "integracao-e2e")
    subir = _indice(lista, "docker compose up -d --build")
    esperar = _indice(lista, "seq 1 60")
    integracao = _indice(lista, "dotnet test apps/api/Api.IntegrationTests")
    e2e = _indice(lista, "npm run e2e")
    assert subir < esperar < integracao < e2e
    assert "docker compose logs" in lista[esperar]["run"]
    assert not any("continue-on-error" in p for p in lista), "a falha precisa reprovar o PR"
    derrubar = lista[-1]
    assert derrubar["if"] == "${{ always() }}" and "docker compose down -v" in derrubar["run"]


def test_fixture_deve_reprovar_pelo_motivo_esperado():
    lista = passos(carregar_workflow(ARQUIVO), "e2e-deve-reprovar")
    subir = lista[_indice(lista, "docker compose up -d --build")]["run"]
    assert "docker compose stop api" in subir
    e2e = next(p for p in lista if p.get("id") == "e2e-sem-api")
    assert e2e["continue-on-error"] is True and e2e["run"] == "npm run e2e"
    final = lista[_indice(lista, "E2E_OUTCOME")]
    assert lista.index(e2e) < lista.index(final)
    assert "steps.e2e-sem-api.outcome" in yaml.safe_dump(final)
    assert "failure" in final["run"] and "exit 1" in final["run"]
    assert "502" in final["run"] and "resultado-e2e.json" in final["run"]
    mensagem = re.search(r"grep -q '([^']+)'", final["run"]).group(1)
    assert mensagem in (WEB / "e2e" / "versao.spec.ts").read_text(encoding="utf-8")


def test_projeto_de_integracao_fica_fora_da_solucao_do_cenario_03():
    projeto = API / "Api.IntegrationTests" / "Api.IntegrationTests.csproj"
    assert projeto.is_file()
    assert "Api.IntegrationTests" not in (API / "Api.slnx").read_text(encoding="utf-8")
    assert "Api.IntegrationTests/" in (API / ".dockerignore").read_text(encoding="utf-8")


def test_integracao_reprova_sem_endereco_em_vez_de_pular():
    codigo = (API / "Api.IntegrationTests" / "Ambiente.cs").read_text(encoding="utf-8")
    assert '"API_URL"' in codigo and '"WEB_URL"' in codigo
    assert "throw new InvalidOperationException" in codigo
    testes = "".join(p.read_text(encoding="utf-8") for p in (API / "Api.IntegrationTests").glob("*Tests.cs"))
    assert "Skip" not in testes


def test_web_separa_vitest_e_playwright():
    pacote = json.loads((WEB / "package.json").read_text(encoding="utf-8"))
    assert pacote["scripts"]["e2e"] == "playwright test"
    assert "@playwright/test" in pacote["devDependencies"]
    assert "e2e/**" in (WEB / "vitest.config.ts").read_text(encoding="utf-8")
    config = (WEB / "playwright.config.ts").read_text(encoding="utf-8")
    assert "testDir: './e2e'" in config and "process.env.WEB_URL" in config
    assert "outputFile: 'resultado-e2e.json'" in config
    ignorados = (WEB / ".dockerignore").read_text(encoding="utf-8").split()
    assert "e2e" in ignorados and "playwright.config.ts" in ignorados
