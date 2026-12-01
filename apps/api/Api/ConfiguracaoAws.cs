using Amazon.Extensions.Configuration.SystemsManager;
using Amazon.SimpleSystemsManagement.Model;

namespace Api;

/// <summary>
/// Lê a configuração do ambiente na AWS (cenário 17): os parâmetros de um caminho
/// do SSM Parameter Store e o token guardado no Secrets Manager. Sem as variáveis
/// AWS_SSM_CAMINHO e AWS_SEGREDO_TOKEN nada muda, e a API usa só as fontes padrão,
/// como nos cenários 09 a 11.
/// </summary>
public static class ConfiguracaoAws
{
    /// <summary>Chave em que a API guarda o token, a mesma do cenário 09.</summary>
    public const string ChaveToken = "APP_TOKEN_DEMONSTRACAO";

    /// <summary>Prefixo pelo qual o SSM entrega segredos do Secrets Manager.</summary>
    public const string PrefixoSecretsManager = "/aws/reference/secretsmanager/";

    public static ConfigurationManager AdicionarConfiguracaoAws(this ConfigurationManager configuracao)
    {
        // Ex.: /c3dm-exemplo/homologacao/. O parâmetro .../app_env vira a chave
        // app_env, e as chaves de configuração não diferenciam maiúsculas de
        // minúsculas: a API o lê como APP_ENV.
        var caminho = configuracao["AWS_SSM_CAMINHO"];
        if (!string.IsNullOrWhiteSpace(caminho))
        {
            configuracao.AddSystemsManager(caminho);
        }

        // Ex.: c3dm-exemplo/homologacao/token_demonstracao.
        var segredo = configuracao["AWS_SEGREDO_TOKEN"];
        if (!string.IsNullOrWhiteSpace(segredo))
        {
            configuracao.AddSystemsManager(fonte =>
            {
                fonte.Path = PrefixoSecretsManager + segredo;
                fonte.ParameterProcessor = new ProcessadorToken();
            });
        }

        // As duas fontes são obrigatórias: se a AWS não responder ou o item não
        // existir, a API não sobe, em vez de subir com configuração incompleta.
        return configuracao;
    }
}

/// <summary>
/// Grava o valor do segredo na chave <see cref="ConfiguracaoAws.ChaveToken"/>,
/// qualquer que seja o nome devolvido pela API.
/// </summary>
public sealed class ProcessadorToken : IParameterProcessor
{
    public IDictionary<string, string> ProcessParameters(IEnumerable<Parameter> parameters, string path) =>
        parameters
            .Where(p => !string.IsNullOrEmpty(p.Value))
            .Take(1)
            .ToDictionary(_ => ConfiguracaoAws.ChaveToken, p => p.Value, StringComparer.OrdinalIgnoreCase);
}
