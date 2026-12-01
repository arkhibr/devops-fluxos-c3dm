using System.Security.Cryptography;
using System.Text;
using Api;

var builder = WebApplication.CreateBuilder(args);
builder.Configuration.AdicionarConfiguracaoAws();
builder.AdicionarObservabilidade();
builder.Services.AddSingleton<InjecaoDeFalha>();

var app = builder.Build();
var falha = app.Services.GetRequiredService<InjecaoDeFalha>();

app.UseMiddleware<CabecalhosSeguranca>();

app.MapGet("/health", () => Results.Ok(new { status = "healthy" }));

app.MapGet("/api/v1/versao", (IConfiguration configuracao, ILogger<Program> logger) =>
{
    var cor = configuracao["APP_COLOR"] ?? "nenhuma";
    if (falha.DeveFalhar())
    {
        logger.LogWarning("Falha injetada em {Rota} da cor {Cor} com taxa {Taxa}", "/api/v1/versao", cor, falha.Taxa);
        return Results.Problem(
            title: $"Falha injetada pela variável {InjecaoDeFalha.Variavel}",
            statusCode: StatusCodes.Status500InternalServerError);
    }
    return Results.Ok(new
    {
        versao = configuracao["APP_VERSION"] ?? "dev",
        cor,
        ambiente = configuracao["APP_ENV"] ?? "local",
    });
});

// Demonstra o uso do token sem expô-lo: responde 200 só a quem apresenta o mesmo
// valor no cabeçalho X-Token-Demonstracao. A comparação leva o mesmo tempo
// qualquer que seja o valor recebido, para não revelar o token aos poucos.
app.MapGet("/api/v1/acesso", (HttpRequest requisicao, IConfiguration configuracao) =>
{
    var esperado = configuracao[ConfiguracaoAws.ChaveToken];
    if (string.IsNullOrEmpty(esperado))
    {
        return Results.Problem("Token de demonstração não configurado.", statusCode: StatusCodes.Status503ServiceUnavailable);
    }

    var recebido = requisicao.Headers["X-Token-Demonstracao"].ToString();
    var iguais = CryptographicOperations.FixedTimeEquals(
        SHA256.HashData(Encoding.UTF8.GetBytes(recebido)),
        SHA256.HashData(Encoding.UTF8.GetBytes(esperado)));
    return iguais ? Results.Ok(new { autorizado = true }) : Results.Unauthorized();
});

app.Run();

public partial class Program { }
