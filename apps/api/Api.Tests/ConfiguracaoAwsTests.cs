using System.Net;
using System.Net.Http.Json;
using System.Text.Json;
using Amazon.SimpleSystemsManagement.Model;
using Microsoft.AspNetCore.Mvc.Testing;
using Microsoft.Extensions.Configuration;

namespace Api.Tests;

public class ConfiguracaoAwsTests
{
    private const string Token = "token-de-teste";

    private static HttpClient CriarCliente(string? token) =>
        new WebApplicationFactory<Program>().WithWebHostBuilder(b =>
        {
            if (token is not null) b.UseSetting(ConfiguracaoAws.ChaveToken, token);
        }).CreateClient();

    private static async Task<HttpStatusCode> Acessar(HttpClient cliente, string? token)
    {
        using var requisicao = new HttpRequestMessage(HttpMethod.Get, "/api/v1/acesso");
        if (token is not null) requisicao.Headers.Add("X-Token-Demonstracao", token);
        using var resposta = await cliente.SendAsync(requisicao);
        return resposta.StatusCode;
    }

    [Fact]
    public async Task Acesso_com_o_token_configurado_e_autorizado()
    {
        using var cliente = CriarCliente(Token);
        using var requisicao = new HttpRequestMessage(HttpMethod.Get, "/api/v1/acesso");
        requisicao.Headers.Add("X-Token-Demonstracao", Token);
        using var resposta = await cliente.SendAsync(requisicao);

        Assert.Equal(HttpStatusCode.OK, resposta.StatusCode);
        var corpo = await resposta.Content.ReadFromJsonAsync<JsonElement>();
        Assert.True(corpo.GetProperty("autorizado").GetBoolean());
        Assert.DoesNotContain(Token, await resposta.Content.ReadAsStringAsync());
    }

    [Theory]
    [InlineData(null)]
    [InlineData("")]
    [InlineData("outro-token")]
    [InlineData("token-de-test")]
    public async Task Acesso_sem_o_token_certo_e_recusado(string? enviado)
    {
        using var cliente = CriarCliente(Token);

        Assert.Equal(HttpStatusCode.Unauthorized, await Acessar(cliente, enviado));
    }

    [Fact]
    public async Task Acesso_sem_token_configurado_indica_servico_indisponivel()
    {
        using var cliente = CriarCliente(null);

        Assert.Equal(HttpStatusCode.ServiceUnavailable, await Acessar(cliente, Token));
    }

    [Fact]
    public void Sem_variaveis_da_aws_nenhuma_fonte_e_acrescentada()
    {
        var configuracao = new ConfigurationManager();
        var antes = ((IConfigurationBuilder)configuracao).Sources.Count;

        configuracao.AdicionarConfiguracaoAws();

        Assert.Equal(antes, ((IConfigurationBuilder)configuracao).Sources.Count);
    }

    [Fact]
    public void Processador_grava_o_segredo_na_chave_do_token_qualquer_que_seja_o_nome()
    {
        var parametros = new[]
        {
            new Parameter { Name = "c3dm-exemplo/homologacao/token_demonstracao", Value = "valor" },
        };

        var resultado = new ProcessadorToken().ProcessParameters(
            parametros, ConfiguracaoAws.PrefixoSecretsManager + "c3dm-exemplo/homologacao/token_demonstracao");

        Assert.Equal("valor", Assert.Single(resultado).Value);
        Assert.Equal("app_token_demonstracao", resultado.Keys.Single(), ignoreCase: true);
    }

    [Fact]
    public void Processador_ignora_segredo_vazio()
    {
        var resultado = new ProcessadorToken().ProcessParameters([new Parameter { Name = "x", Value = "" }], "x");

        Assert.Empty(resultado);
    }
}
