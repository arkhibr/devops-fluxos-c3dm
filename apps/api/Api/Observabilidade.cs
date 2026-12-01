using System.Globalization;
using OpenTelemetry;
using OpenTelemetry.Logs;
using OpenTelemetry.Metrics;
using OpenTelemetry.Resources;
using OpenTelemetry.Trace;

namespace Api;

/// <summary>Logs estruturados, métricas e traces da API pelo OpenTelemetry (cenário 18).</summary>
public static class Observabilidade
{
    public const string NomeServico = "c3dm-api";

    /// <summary>
    /// Registra os três sinais. O envio ao coletor só é ligado quando a variável
    /// OTEL_EXPORTER_OTLP_ENDPOINT existe, de modo que a API roda sem coletor nos
    /// testes e nos cenários que não sobem a pilha de observabilidade.
    /// </summary>
    public static WebApplicationBuilder AdicionarObservabilidade(this WebApplicationBuilder builder)
    {
        var configuracao = builder.Configuration;

        builder.Logging.AddJsonConsole(opcoes =>
        {
            opcoes.IncludeScopes = true;
            opcoes.UseUtcTimestamp = true;
            opcoes.TimestampFormat = "yyyy-MM-ddTHH:mm:ss.fffZ";
        });

        var otel = builder.Services.AddOpenTelemetry()
            .ConfigureResource(recurso => recurso
                .AddService(NomeServico, serviceVersion: configuracao["APP_VERSION"] ?? "dev")
                .AddAttributes(new Dictionary<string, object>
                {
                    ["app.color"] = configuracao["APP_COLOR"] ?? "nenhuma",
                    ["deployment.environment.name"] = configuracao["APP_ENV"] ?? "local",
                }))
            .WithTracing(traces => traces.AddAspNetCoreInstrumentation())
            .WithMetrics(metricas => metricas.AddAspNetCoreInstrumentation())
            .WithLogging();

        if (!string.IsNullOrWhiteSpace(configuracao["OTEL_EXPORTER_OTLP_ENDPOINT"]))
        {
            otel.UseOtlpExporter();
        }

        return builder;
    }
}

/// <summary>
/// Injeção de falha para fins didáticos: a variável APP_TAXA_ERRO, entre 0 e 1, define
/// a fração das requisições a /api/v1/versao que respondem 500. O padrão é 0.
/// </summary>
public sealed class InjecaoDeFalha
{
    public const string Variavel = "APP_TAXA_ERRO";

    public double Taxa { get; }

    public InjecaoDeFalha(IConfiguration configuracao)
    {
        var valor = configuracao[Variavel];
        if (string.IsNullOrWhiteSpace(valor))
        {
            Taxa = 0;
            return;
        }
        if (!double.TryParse(valor, NumberStyles.Float, CultureInfo.InvariantCulture, out var taxa)
            || double.IsNaN(taxa) || taxa < 0 || taxa > 1)
        {
            throw new InvalidOperationException(
                $"{Variavel} deve ser um número entre 0 e 1 com ponto decimal, mas vale '{valor}'.");
        }
        Taxa = taxa;
    }

    public bool DeveFalhar() => Taxa > 0 && Random.Shared.NextDouble() < Taxa;
}
