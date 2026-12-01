using System.Net;
using System.Net.Http.Json;
using System.Text.Json;

namespace Api.IntegrationTests;

/// <summary>
/// Exercita a integração entre a web e a API: o NGINX da imagem web repassa /api/ ao
/// serviço api da rede do compose. Um erro no nome do serviço ou na regra de proxy
/// só aparece com os dois contêineres juntos.
/// </summary>
public class WebComApiTests
{
    [Fact]
    public async Task Web_repassa_a_consulta_de_versao_para_a_api()
    {
        using var web = Ambiente.Cliente(Ambiente.WebUrl);
        using var api = Ambiente.Cliente(Ambiente.ApiUrl);

        var pelaWeb = await web.GetFromJsonAsync<JsonElement>("/api/v1/versao");
        var direto = await api.GetFromJsonAsync<JsonElement>("/api/v1/versao");

        Assert.Equal(direto.GetRawText(), pelaWeb.GetRawText());
    }

    [Fact]
    public async Task Web_entrega_a_pagina_inicial()
    {
        using var web = Ambiente.Cliente(Ambiente.WebUrl);
        var resposta = await web.GetAsync("/");

        Assert.Equal(HttpStatusCode.OK, resposta.StatusCode);
        Assert.Equal("text/html", resposta.Content.Headers.ContentType?.MediaType);
    }
}
