using System.Net;
using System.Net.Http.Json;
using System.Text.Json;

namespace Api.IntegrationTests;

/// <summary>
/// Exercita a imagem de contêiner da API, com a configuração que o compose entrega a ela.
/// </summary>
public class ApiEmExecucaoTests
{
    [Fact]
    public async Task Health_responde_healthy()
    {
        using var cliente = Ambiente.Cliente(Ambiente.ApiUrl);
        var resposta = await cliente.GetAsync("/health");

        Assert.Equal(HttpStatusCode.OK, resposta.StatusCode);
        var corpo = await resposta.Content.ReadFromJsonAsync<JsonElement>();
        Assert.Equal("healthy", corpo.GetProperty("status").GetString());
    }

    [Fact]
    public async Task Versao_reflete_as_variaveis_do_conteiner()
    {
        using var cliente = Ambiente.Cliente(Ambiente.ApiUrl);
        var corpo = await cliente.GetFromJsonAsync<JsonElement>("/api/v1/versao");

        Assert.Equal(Ambiente.VersaoEsperada, corpo.GetProperty("versao").GetString());
        Assert.Equal(Ambiente.AmbienteEsperado, corpo.GetProperty("ambiente").GetString());
    }

    [Fact]
    public async Task Imagem_publicada_mantem_os_cabecalhos_de_seguranca()
    {
        using var cliente = Ambiente.Cliente(Ambiente.ApiUrl);
        var resposta = await cliente.GetAsync("/api/v1/versao");

        Assert.Equal("nosniff", resposta.Headers.GetValues("X-Content-Type-Options").Single());
        Assert.Equal("DENY", resposta.Headers.GetValues("X-Frame-Options").Single());
        Assert.Equal("no-store", resposta.Headers.GetValues("Cache-Control").Single());
    }

    [Fact]
    public async Task Rota_inexistente_responde_404()
    {
        using var cliente = Ambiente.Cliente(Ambiente.ApiUrl);
        var resposta = await cliente.GetAsync("/api/v1/rota-que-nao-existe");

        Assert.Equal(HttpStatusCode.NotFound, resposta.StatusCode);
    }
}
