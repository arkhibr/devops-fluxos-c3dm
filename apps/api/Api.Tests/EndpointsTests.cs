using System.Net;
using System.Net.Http.Json;
using System.Text.Json;
using Microsoft.AspNetCore.Mvc.Testing;

namespace Api.Tests;

public class EndpointsTests
{
    private static WebApplicationFactory<Program> CriarFabrica(
        string? versao = null, string? cor = null, string? ambiente = null,
        string? taxaErro = null, string? coletor = null) =>
        new WebApplicationFactory<Program>().WithWebHostBuilder(b =>
        {
            if (versao is not null) b.UseSetting("APP_VERSION", versao);
            if (cor is not null) b.UseSetting("APP_COLOR", cor);
            if (ambiente is not null) b.UseSetting("APP_ENV", ambiente);
            if (taxaErro is not null) b.UseSetting("APP_TAXA_ERRO", taxaErro);
            if (coletor is not null) b.UseSetting("OTEL_EXPORTER_OTLP_ENDPOINT", coletor);
        });

    [Fact]
    public async Task Health_retorna_healthy()
    {
        using var fabrica = CriarFabrica();
        var resposta = await fabrica.CreateClient().GetAsync("/health");

        Assert.Equal(HttpStatusCode.OK, resposta.StatusCode);
        var corpo = await resposta.Content.ReadFromJsonAsync<JsonElement>();
        Assert.Equal("healthy", corpo.GetProperty("status").GetString());
    }

    [Fact]
    public async Task Versao_usa_variaveis_de_ambiente()
    {
        using var fabrica = CriarFabrica("1.2.3", "green", "homologacao");
        var resposta = await fabrica.CreateClient().GetAsync("/api/v1/versao");

        Assert.Equal(HttpStatusCode.OK, resposta.StatusCode);
        var corpo = await resposta.Content.ReadFromJsonAsync<JsonElement>();
        Assert.Equal("1.2.3", corpo.GetProperty("versao").GetString());
        Assert.Equal("green", corpo.GetProperty("cor").GetString());
        Assert.Equal("homologacao", corpo.GetProperty("ambiente").GetString());
    }

    [Fact]
    public async Task Versao_sem_variaveis_usa_padroes()
    {
        using var fabrica = CriarFabrica();
        var corpo = await fabrica.CreateClient().GetFromJsonAsync<JsonElement>("/api/v1/versao");

        Assert.Equal("dev", corpo.GetProperty("versao").GetString());
        Assert.Equal("nenhuma", corpo.GetProperty("cor").GetString());
        Assert.Equal("local", corpo.GetProperty("ambiente").GetString());
    }

    [Fact]
    public async Task Respostas_trazem_cabecalhos_de_seguranca()
    {
        using var fabrica = CriarFabrica();
        var resposta = await fabrica.CreateClient().GetAsync("/health");

        Assert.Equal("nosniff", resposta.Headers.GetValues("X-Content-Type-Options").Single());
        Assert.Equal("DENY", resposta.Headers.GetValues("X-Frame-Options").Single());
        Assert.Equal("default-src 'none'; frame-ancestors 'none'",
            resposta.Headers.GetValues("Content-Security-Policy").Single());
        Assert.Equal("no-referrer", resposta.Headers.GetValues("Referrer-Policy").Single());
        Assert.Equal("same-origin", resposta.Headers.GetValues("Cross-Origin-Resource-Policy").Single());
        Assert.Equal("no-store", resposta.Headers.GetValues("Cache-Control").Single());
    }

    [Fact]
    public async Task Taxa_de_erro_1_faz_a_versao_responder_500()
    {
        using var fabrica = CriarFabrica(taxaErro: "1");
        var resposta = await fabrica.CreateClient().GetAsync("/api/v1/versao");

        Assert.Equal(HttpStatusCode.InternalServerError, resposta.StatusCode);
        var corpo = await resposta.Content.ReadFromJsonAsync<JsonElement>();
        Assert.Contains("APP_TAXA_ERRO", corpo.GetProperty("title").GetString());
    }

    [Fact]
    public async Task Taxa_de_erro_nao_afeta_o_health()
    {
        using var fabrica = CriarFabrica(taxaErro: "1");
        var resposta = await fabrica.CreateClient().GetAsync("/health");

        Assert.Equal(HttpStatusCode.OK, resposta.StatusCode);
    }

    [Fact]
    public async Task Taxa_de_erro_0_mantem_a_versao_saudavel()
    {
        using var fabrica = CriarFabrica(taxaErro: "0");
        var cliente = fabrica.CreateClient();

        for (var i = 0; i < 20; i++)
        {
            var resposta = await cliente.GetAsync("/api/v1/versao");
            Assert.Equal(HttpStatusCode.OK, resposta.StatusCode);
        }
    }

    [Theory]
    [InlineData("abc")]
    [InlineData("1.5")]
    [InlineData("-0.1")]
    [InlineData("0,5")]
    public void Taxa_de_erro_invalida_impede_a_inicializacao(string taxa)
    {
        using var fabrica = CriarFabrica(taxaErro: taxa);

        var erro = Assert.ThrowsAny<Exception>(() => fabrica.CreateClient());
        Assert.Contains("APP_TAXA_ERRO", erro.ToString());
    }

    [Fact]
    public async Task Api_responde_com_o_envio_ao_coletor_ligado_e_sem_coletor_no_ar()
    {
        using var fabrica = CriarFabrica(coletor: "http://127.0.0.1:1");
        var resposta = await fabrica.CreateClient().GetAsync("/api/v1/versao");

        Assert.Equal(HttpStatusCode.OK, resposta.StatusCode);
    }
}
