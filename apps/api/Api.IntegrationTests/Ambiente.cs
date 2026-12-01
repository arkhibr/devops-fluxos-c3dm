namespace Api.IntegrationTests;

/// <summary>
/// Endereços e valores esperados do ambiente em execução, lidos de variáveis de ambiente.
/// A ausência de API_URL ou WEB_URL reprova o teste em vez de pulá-lo: um teste de
/// integração que não encontra o sistema não pode terminar verde.
/// </summary>
internal static class Ambiente
{
    public static Uri ApiUrl => Endereco("API_URL");

    public static Uri WebUrl => Endereco("WEB_URL");

    public static string VersaoEsperada => Environment.GetEnvironmentVariable("VERSAO_ESPERADA") ?? "integracao";

    public static string AmbienteEsperado => Environment.GetEnvironmentVariable("AMBIENTE_ESPERADO") ?? "integracao";

    public static HttpClient Cliente(Uri endereco) => new() { BaseAddress = endereco, Timeout = TimeSpan.FromSeconds(10) };

    private static Uri Endereco(string variavel)
    {
        var valor = Environment.GetEnvironmentVariable(variavel);
        if (string.IsNullOrWhiteSpace(valor))
        {
            throw new InvalidOperationException(
                $"Defina {variavel} com o endereço do serviço em execução, por exemplo http://localhost:8080. " +
                "Suba o ambiente com cenarios/19-integracao-ponta-a-ponta/compose.yml.");
        }
        return new Uri(valor);
    }
}
