using Api;

var builder = WebApplication.CreateBuilder(args);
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

app.Run();

public partial class Program { }
