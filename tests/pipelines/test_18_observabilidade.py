"""Testes do cenário 18: taxa de erro lida das métricas e ligação com os cenários 10 e 11."""
import importlib.util
import json
import subprocess
import sys
import threading
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest
import yaml

from workflows import RAIZ, carregar_workflow, passos

PASTA = RAIZ / "cenarios" / "18-observabilidade"
CAMINHO = PASTA / "taxa_erro.py"
especificacao = importlib.util.spec_from_file_location("taxa_erro", CAMINHO)
taxa_erro = importlib.util.module_from_spec(especificacao)
especificacao.loader.exec_module(taxa_erro)

DADOS = json.loads((RAIZ / "tests" / "pipelines" / "dados" / "prometheus-canario.json").read_text(encoding="utf-8"))
ARQ_18 = "18-observabilidade.yml"


def _yaml(caminho):
    return yaml.safe_load(caminho.read_text(encoding="utf-8"))


# Decisão com dados de exemplo.

def test_consultas_filtram_a_rota_e_os_codigos_5xx():
    total, erros = taxa_erro.montar_consultas('app_color="canario"')
    assert total == (
        'sum(http_server_request_duration_seconds_count{app_color="canario",http_route="/api/v1/versao"})'
    )
    assert erros.startswith("sum(http_server_request_duration_seconds_count{app_color=\"canario\"")
    assert 'http_response_status_code=~"5.."' in erros


def test_consultas_sem_filtro_usam_so_a_rota():
    total, _ = taxa_erro.montar_consultas("")
    assert total == 'sum(http_server_request_duration_seconds_count{http_route="/api/v1/versao"})'


def test_valor_le_o_vetor_e_trata_serie_ausente_como_zero():
    assert taxa_erro.valor(DADOS["com_erros"]["total"]) == 22
    assert taxa_erro.valor(DADOS["saudavel"]["erros"]) == 0


def test_valor_rejeita_resposta_de_erro():
    with pytest.raises(ValueError, match="recusou"):
        taxa_erro.valor({"status": "error", "error": "parse error"})


def _decidir(caso: str, limite: float = 0.05, minimo: int = 10) -> dict:
    total = taxa_erro.valor(DADOS[caso]["total"])
    erros = taxa_erro.valor(DADOS[caso]["erros"])
    return taxa_erro.avaliar(total, erros, limite, minimo)


def test_canario_saudavel_aprova():
    r = _decidir("saudavel")
    assert r["aprovado"] is True
    assert r["requisicoes"] == 24 and r["erros"] == 0 and r["taxa_erro"] == 0


def test_canario_com_erros_reprova_pela_taxa():
    r = _decidir("com_erros")
    assert r["aprovado"] is False
    assert r["taxa_erro"] == 0.5
    assert "acima do limite" in r["motivo"]


def test_canario_sem_metricas_reprova_por_falta_de_dados():
    r = _decidir("sem_metricas")
    assert r["aprovado"] is False
    assert r["requisicoes"] == 0
    assert "sem dados suficientes" in r["motivo"]


def test_taxa_igual_ao_limite_aprova():
    assert taxa_erro.avaliar(100, 5, 0.05, 10)["aprovado"] is True
    assert taxa_erro.avaliar(100, 6, 0.05, 10)["aprovado"] is False


# Espera pelo mínimo de requisições.

class _Prometheus:
    """Responde à consulta do total com uma sequência de valores e à de erros com um valor fixo."""

    def __init__(self, totais, erros=0, falhas=0):
        self.totais = list(totais)
        self.erros = erros
        self.falhas = falhas
        self.consultas = []

    def __call__(self, _url, consulta):
        self.consultas.append(consulta)
        if "5.." in consulta:
            return {"status": "success", "data": {"result": [{"value": [0, str(self.erros)]}]}}
        if self.falhas:
            self.falhas -= 1
            raise ConnectionRefusedError("Prometheus ainda subindo")
        atual = self.totais.pop(0) if len(self.totais) > 1 else self.totais[0]
        return {"status": "success", "data": {"result": [{"value": [0, str(atual)]}]}}


def test_coletar_espera_o_minimo_e_tolera_prometheus_indisponivel():
    falso = _Prometheus([0, 4, 12], erros=1, falhas=2)
    esperas = []
    total, erros = taxa_erro.coletar("http://x", "", 10, 60, consulta=falso, dormir=esperas.append)
    assert (total, erros) == (12, 1)
    assert len(esperas) == 4


def test_coletar_assentar_relê_o_total_depois_do_minimo():
    falso = _Prometheus([10, 21], erros=2)
    esperas = []
    total, _ = taxa_erro.coletar("http://x", "", 10, 60, assentar=12, consulta=falso, dormir=esperas.append)
    assert total == 21
    assert esperas == [12]


def test_coletar_devolve_o_que_houver_quando_o_tempo_acaba():
    falso = _Prometheus([3])
    total, _ = taxa_erro.coletar("http://x", "", 10, 0, consulta=falso, dormir=lambda _s: None)
    assert total == 3


def test_coletar_propaga_a_falha_de_conexao_no_fim_da_espera():
    falso = _Prometheus([0], falhas=5)
    with pytest.raises(ConnectionRefusedError):
        taxa_erro.coletar("http://x", "", 10, 0, consulta=falso, dormir=lambda _s: None)


def test_consultar_rejeita_esquema_que_nao_seja_http():
    with pytest.raises(ValueError, match="inválido"):
        taxa_erro.consultar("file:///etc/passwd", "up")


# Programa completo contra um Prometheus falso em HTTP.

@pytest.fixture
def prometheus_falso():
    estado = {"caso": "saudavel"}

    class Tratador(BaseHTTPRequestHandler):
        def do_GET(self):  # noqa: N802 - nome exigido pelo BaseHTTPRequestHandler
            consulta = urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query)["query"][0]
            chave = "erros" if "5.." in consulta else "total"
            corpo = json.dumps(DADOS[estado["caso"]][chave]).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(corpo)

        def log_message(self, *_args):
            pass

    servidor = ThreadingHTTPServer(("127.0.0.1", 0), Tratador)
    threading.Thread(target=servidor.serve_forever, daemon=True).start()
    yield estado, f"http://127.0.0.1:{servidor.server_address[1]}"
    servidor.shutdown()


@pytest.mark.parametrize("caso, codigo", [("saudavel", 0), ("com_erros", 1), ("sem_metricas", 1)])
def test_main_contra_o_prometheus(prometheus_falso, caso, codigo):
    estado, url = prometheus_falso
    estado["caso"] = caso
    resultado = subprocess.run(
        [sys.executable, str(CAMINHO), "--prometheus", url, "--filtro", 'app_color="canario"',
         "--limite", "0.05", "--minimo", "10", "--aguardar", "0"],
        capture_output=True, text=True, check=False,
    )
    assert resultado.returncode == codigo, resultado.stderr
    assert json.loads(resultado.stdout)["aprovado"] is (codigo == 0)


def test_main_rejeita_limite_fora_do_intervalo():
    resultado = subprocess.run(
        [sys.executable, str(CAMINHO), "--limite", "5"], capture_output=True, text=True, check=False,
    )
    assert resultado.returncode == 2
    assert "--limite" in resultado.stderr


# Arquivos do cenário.

def test_pilha_usa_imagens_com_versao_fixa_e_portas_locais():
    servicos = _yaml(PASTA / "compose.yml")["services"]
    assert set(servicos) == {"coletor", "prometheus", "jaeger"}
    for nome, servico in servicos.items():
        imagem = servico["image"]
        assert ":" in imagem and not imagem.endswith((":latest", ":nightly")), nome
        assert all(porta.startswith("127.0.0.1:") for porta in servico.get("ports", [])), nome
    assert set(servicos["coletor"]["depends_on"]) == {"prometheus", "jaeger"}


def test_coletor_local_entrega_cada_sinal_a_um_destino():
    pipelines = _yaml(PASTA / "coletor.yaml")["service"]["pipelines"]
    assert pipelines["metrics"]["exporters"] == ["prometheus"]
    assert pipelines["traces"]["exporters"] == ["otlp_grpc/jaeger"]
    assert pipelines["logs"]["exporters"] == ["debug"]
    assert all(p["receivers"] == ["otlp"] for p in pipelines.values())
    prometheus = _yaml(PASTA / "prometheus.yml")
    assert prometheus["scrape_configs"][0]["static_configs"][0]["targets"] == ["coletor:8889"]


def test_coletor_aws_usa_cloudwatch_e_xray_sem_credenciais():
    texto = (PASTA / "coletor-aws.yaml").read_text(encoding="utf-8")
    pipelines = yaml.safe_load(texto)["service"]["pipelines"]
    assert pipelines["metrics"]["exporters"] == ["awsemf"]
    assert pipelines["traces"]["exporters"] == ["awsxray"]
    assert pipelines["logs"]["exporters"] == ["awscloudwatchlogs"]
    for proibido in ("access_key", "secret", "AKIA"):
        assert proibido not in texto


def test_api_do_cenario_aponta_para_o_coletor():
    api = _yaml(PASTA / "compose.api.yml")
    assert api["include"] == [{"path": "compose.yml"}]
    ambiente = api["services"]["api"]["environment"]
    assert ambiente["OTEL_EXPORTER_OTLP_ENDPOINT"] == "http://coletor:4317"
    assert "TAXA_ERRO" in ambiente["APP_TAXA_ERRO"]


def test_api_registra_o_opentelemetry():
    projeto = (RAIZ / "apps" / "api" / "Api" / "Api.csproj").read_text(encoding="utf-8")
    for pacote in ("OpenTelemetry.Extensions.Hosting", "OpenTelemetry.Instrumentation.AspNetCore",
                   "OpenTelemetry.Exporter.OpenTelemetryProtocol"):
        assert f'Include="{pacote}"' in projeto
    assert "AdicionarObservabilidade()" in (RAIZ / "apps" / "api" / "Api" / "Program.cs").read_text(encoding="utf-8")


# Workflow 18.

def test_18_gatilhos_e_permissoes():
    wf = carregar_workflow(ARQ_18)
    assert set(wf["on"]) == {"pull_request", "push", "workflow_dispatch"}
    for evento in ("pull_request", "push"):
        assert {"apps/api/**", "cenarios/18-observabilidade/**"} <= set(wf["on"][evento]["paths"])
    assert wf["permissions"] == {"contents": "read"}


def test_18_verifica_os_tres_sinais_e_a_configuracao_aws():
    lista = passos(carregar_workflow(ARQ_18), "observabilidade")
    texto = "\n".join(p.get("run", "") for p in lista)
    assert "taxa_erro.py --limite 0.5" in texto
    assert "taxa_erro.py --limite 0.05" in texto
    assert "16686/api/v3/services" in texto and 'index("c3dm-api")' in texto
    assert "TraceId" in texto and "log records" in texto
    assert "validate --config=/etc/otelcol/coletor-aws.yaml" in texto
    assert lista[-1]["if"] == "always()" and "down -v" in lista[-1]["run"]


# Ligação com os cenários 10 e 11.

@pytest.mark.parametrize("pasta, servicos", [("10-blue-green", ("blue", "green")), ("11-canario", ("estavel", "canario"))])
def test_cenarios_de_implantacao_incluem_a_pilha(pasta, servicos):
    compose = _yaml(RAIZ / "cenarios" / pasta / "compose.yml")
    assert compose["include"] == [{"path": "../18-observabilidade/compose.yml"}]
    for nome in servicos:
        assert compose["services"][nome]["environment"]["OTEL_EXPORTER_OTLP_ENDPOINT"] == "http://coletor:4317"


def test_11_decide_pela_taxa_de_erro_das_metricas_antes_de_promover():
    lista = passos(carregar_workflow("11-canario.yml"), "implantar")
    metricas = next(i for i, p in enumerate(lista) if "taxa_erro.py" in p.get("run", ""))
    run = lista[metricas]["run"]
    assert "app_color=\"canario\"" in run and "--limite 0.05" in run
    amostra = next(i for i, p in enumerate(lista) if "seq 1 200" in p.get("run", ""))
    promocao = next(i for i, p in enumerate(lista) if "ajustar-pesos.sh fora weight=1" in p.get("run", ""))
    assert amostra < metricas < promocao
    assert "if" not in lista[metricas]


def test_11_forcar_erros_injeta_falha_no_canario():
    lista = passos(carregar_workflow("11-canario.yml"), "implantar")
    subida = next(p for p in lista if "compose.yml up -d" in p.get("run", ""))
    assert "inputs.forcar_erros" in subida["env"]["TAXA_ERRO_CANARIO"]
    assert not any("stop canario" in p.get("run", "") for p in lista)
    compose = _yaml(RAIZ / "cenarios" / "11-canario" / "compose.yml")
    assert compose["services"]["canario"]["environment"]["APP_TAXA_ERRO"] == "${TAXA_ERRO_CANARIO:-0}"
    assert "APP_TAXA_ERRO" not in compose["services"]["estavel"]["environment"]
