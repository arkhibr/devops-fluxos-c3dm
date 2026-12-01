# Política de segurança

Este repositório é material didático. As aplicações de `apps/` existem para exercitar a esteira e não são operadas em produção. Mesmo assim, recebemos relatos de vulnerabilidades, principalmente nos itens que outros repositórios podem reutilizar.

## O que está no escopo

- Os *workflows* reutilizáveis `lib-*.yml` e as *composite actions* de `.github/actions/`, publicados pela *tag* móvel `v1`.
- Os *workflows* dos cenários, em `.github/workflows/`, quando permitirem execução de código não confiável, vazamento de segredos ou escalada das permissões do `GITHUB_TOKEN`.
- Os *scripts* dos cenários, em `cenarios/`.
- As aplicações de `apps/`, quando a falha puder ser copiada por quem usa o código como referência.

## Versões atendidas

| Versão | Atendida |
| --- | --- |
| Ramo `main` e *tag* móvel `v1` | Sim |
| *Tags* anteriores fixadas, como `v1.0.0` | Não. Atualize para a `v1` mais recente. |

## Como relatar

Não abra uma *issue* pública, um *pull request* nem uma discussão com os detalhes da falha.

Use o relato privado de vulnerabilidades do GitHub. Na aba **Security** do repositório, clique em **Report a vulnerability** ou acesse diretamente https://github.com/arkhibr/devops-fluxos-c3dm/security/advisories/new. Só os mantenedores veem o relato.

Se o botão não estiver disponível, abra uma *issue* com o título `Contato de segurança` e sem nenhum detalhe técnico. O mantenedor responde com um canal privado.

Inclua no relato:

- o arquivo e a versão, ou o *commit*, afetados;
- os passos para reproduzir;
- o impacto esperado, por exemplo qual segredo ou permissão fica exposto;
- uma sugestão de correção, se houver.

## O que esperar

O repositório é mantido por uma pessoa, sem compromisso de prazo. O mantenedor confirma o recebimento, avalia o relato e, se a falha se confirmar, publica a correção e um *security advisory* no próprio repositório, com crédito a quem relatou, se a pessoa quiser.
