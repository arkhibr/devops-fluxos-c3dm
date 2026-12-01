#!/usr/bin/env python3
"""Lê do Prometheus a taxa de erro da API e decide se ela está dentro do limite.

A métrica é o histograma `http.server.request.duration` que a instrumentação do
ASP.NET Core emite pelo OpenTelemetry. O coletor a expõe ao Prometheus com o nome
`http_server_request_duration_seconds_count`, um contador de requisições por rota,
código de resposta e atributos do recurso, como `app_color`.

O programa espera até que o contador chegue ao mínimo de requisições, porque a
API exporta as métricas em intervalos e o Prometheus as lê em outro intervalo.
Imprime um JSON com o resultado e termina com 0 quando aprova e 1 quando reprova.
"""
import argparse
import json
import sys
import time
import urllib.parse
import urllib.request
from collections.abc import Callable

METRICA = "http_server_request_duration_seconds_count"
ROTA_PADRAO = "/api/v1/versao"


def montar_consultas(filtro: str, rota: str = ROTA_PADRAO) -> tuple[str, str]:
    """Devolve as consultas PromQL do total de requisições e das respostas 5xx."""
    seletor = f'http_route="{rota}"'
    if filtro.strip():
        seletor = f"{filtro.strip()},{seletor}"
    total = f"sum({METRICA}{{{seletor}}})"
    erros = f'sum({METRICA}{{{seletor},http_response_status_code=~"5.."}})'
    return total, erros


def valor(resposta: dict) -> float:
    """Extrai o número de uma resposta de consulta instantânea do Prometheus.

    Um resultado vazio significa que a série não existe, o que vale 0 requisições.
    """
    if resposta.get("status") != "success":
        raise ValueError(f"o Prometheus recusou a consulta: {resposta.get('error', resposta)}")
    resultado = resposta["data"]["result"]
    if not resultado:
        return 0.0
    return float(resultado[0]["value"][1])


def avaliar(requisicoes: float, erros: float, limite: float, minimo: int) -> dict:
    """Reprova sem requisições suficientes nas métricas ou com taxa de erro acima do limite."""
    taxa = erros / requisicoes if requisicoes else 0.0
    base = {"requisicoes": int(requisicoes), "erros": int(erros), "taxa_erro": round(taxa, 4), "limite": limite}
    if requisicoes < minimo:
        return {
            **base,
            "aprovado": False,
            "motivo": (
                f"as métricas registram {int(requisicoes)} requisição(ões) e o mínimo é {minimo}; "
                "sem dados suficientes a versão não é promovida"
            ),
        }
    if taxa > limite:
        return {**base, "aprovado": False, "motivo": f"taxa de erro {taxa:.3f} acima do limite {limite:.3f}"}
    return {**base, "aprovado": True, "motivo": f"taxa de erro {taxa:.3f} dentro do limite {limite:.3f}"}


def consultar(prometheus: str, consulta: str) -> dict:
    """Executa uma consulta instantânea pela API HTTP do Prometheus."""
    if not prometheus.startswith(("http://", "https://")):
        raise ValueError(f"endereço do Prometheus inválido: {prometheus}")
    url = f"{prometheus.rstrip('/')}/api/v1/query?{urllib.parse.urlencode({'query': consulta})}"
    with urllib.request.urlopen(url, timeout=10) as resposta:  # noqa: S310 - esquema validado acima
        return json.load(resposta)


def coletar(
    prometheus: str,
    filtro: str,
    minimo: int,
    aguardar: float,
    intervalo: float = 2.0,
    assentar: float = 0.0,
    consulta: Callable[[str, str], dict] = consultar,
    dormir: Callable[[float], None] = time.sleep,
) -> tuple[float, float]:
    """Consulta até o total chegar ao mínimo ou o tempo de espera acabar.

    Falhas de conexão contam como Prometheus ainda indisponível até o fim da espera.
    Com `assentar` maior que 0, depois de atingir o mínimo o programa espera esse
    tempo e lê de novo, para incluir as requisições que ainda não tinham sido
    exportadas pela API ou lidas pelo Prometheus.
    """
    total, erros = montar_consultas(filtro)
    limite_tempo = time.monotonic() + aguardar
    while True:
        esgotado = time.monotonic() >= limite_tempo
        try:
            requisicoes = valor(consulta(prometheus, total))
        except OSError:
            if esgotado:
                raise
        else:
            if requisicoes >= minimo or esgotado:
                if assentar > 0 and requisicoes >= minimo:
                    dormir(assentar)
                    requisicoes = valor(consulta(prometheus, total))
                return requisicoes, valor(consulta(prometheus, erros))
        dormir(intervalo)


def main(argumentos: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--prometheus", default="http://127.0.0.1:9090", help="endereço do Prometheus")
    parser.add_argument("--filtro", default="", help='rótulos PromQL extras, por exemplo app_color="canario"')
    parser.add_argument("--limite", type=float, required=True, help="taxa de erro máxima aceita, entre 0 e 1")
    parser.add_argument("--minimo", type=int, default=10, help="requisições mínimas nas métricas para decidir")
    parser.add_argument("--aguardar", type=float, default=60, help="segundos de espera pelo mínimo de requisições")
    parser.add_argument(
        "--assentar", type=float, default=0,
        help="segundos de espera depois do mínimo, para a última exportação chegar ao Prometheus",
    )
    args = parser.parse_args(argumentos)
    if not 0 <= args.limite <= 1:
        parser.error("--limite deve ficar entre 0 e 1")

    requisicoes, erros = coletar(args.prometheus, args.filtro, args.minimo, args.aguardar, assentar=args.assentar)
    resultado = avaliar(requisicoes, erros, args.limite, args.minimo)
    print(json.dumps(resultado, ensure_ascii=False))
    return 0 if resultado["aprovado"] else 1


if __name__ == "__main__":
    sys.exit(main())
