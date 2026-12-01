# Trilha de adoção pelo modelo C3DM

Esta página relaciona os cenários do repositório aos níveis do modelo C3DM. As definições do modelo estão na página [Modelo de maturidade C3DM](modelo-c3dm.md). Essa página reúne os níveis, os domínios, a matriz e as fontes do modelo. A página [Autoavaliação](autoavaliacao.md) transforma cada célula da matriz em uma evidência observável. A esteira é a sequência automatizada de compilação, teste e implantação que leva uma alteração do código até o ambiente de execução.

## Cenários por nível do repositório

O modelo atribui níveis a cada domínio, ao passo que o repositório atribui um único nível a cada cenário, o que constitui uma escolha didática do roteiro. O diagrama agrupa os cenários pelo nível do repositório e mostra a sequência de estudo entre os grupos.

```mermaid
flowchart TB
    subgraph FUN["Fundacional"]
        C01["01 Versionamento<br/>semântico"]
        C02["02 Estratégia<br/>de branches"]
    end
    subgraph NOV["Novato"]
        C03["03 CI da API .NET"]
        C04["04 CI da aplicação<br/>React"]
        C05["05 Teste da esteira"]
    end
    subgraph INT["Intermediário"]
        C06["06 Segurança estática"]
        C07["07 Segurança dinâmica"]
        C08["08 Artefato único"]
        C09["09 Ambientes"]
        C15["15 Infraestrutura<br/>como código"]
        C16["16 Front-end<br/>em S3"]
        C17["17 Configuração<br/>e segredos da AWS"]
        C20["20 Cadeia de<br/>suprimentos"]
        C21["21 Planejamento<br/>contínuo"]
    end
    subgraph AVA["Avançado"]
        C10["10 Blue-green"]
        C11["11 Canário"]
        C12["12 Biblioteca<br/>reutilizável"]
        C13["13 Métricas DORA"]
        C18["18 Observabilidade"]
        C19["19 Integração e<br/>ponta a ponta"]
    end
    subgraph ESP["Especialista"]
        C14["14 Sistema existente"]
    end
    FUN -->|"base de CI"| NOV
    NOV -->|"segurança e promoção"| INT
    INT -->|"implantação segura"| AVA
    AVA -->|"adoção"| ESP

    classDef gatilho fill:#E8F1FB,stroke:#1F5FA8,color:#0B2545
    classDef etapa fill:#FFFFFF,stroke:#5B6B7F,color:#1B2733
    classDef verificacao fill:#FFF6E0,stroke:#B7791F,color:#5A3A00
    classDef sucesso fill:#E6F4EA,stroke:#2E7D32,color:#123B17
    classDef artefato fill:#F3E8FD,stroke:#6A3FB5,color:#2D1457
    class C01,C02 gatilho
    class C03,C04,C05 etapa
    class C06,C07,C08,C09,C15,C16,C17,C20,C21 verificacao
    class C10,C11,C12,C13,C18,C19 sucesso
    class C14 artefato
```

A relação entre o agrupamento do repositório e os níveis do modelo varia conforme o cenário. Os cenários [01](cenarios/01.md) e [02](cenarios/02.md) tratam de mensagens de *commit*, versionamento e ramificação. O modelo cita apenas o controle de versão centralizado, no nível Fundacional de integração. Os cenários [03](cenarios/03.md) e [04](cenarios/04.md) e o [cenário 05](cenarios/05.md) colocam compilação e testes automatizados na esteira, o que coincide com o nível Novato de integração e de teste. Os [cenários 06](cenarios/06.md) e [07](cenarios/07.md) executam verificações de segurança. O modelo situa os testes de segurança no nível Avançado do domínio de teste. O repositório os agrupa no nível Intermediário por derivarem dos tópicos sobre ferramentas de segurança no ciclo de desenvolvimento e sobre gestão de segredos, que o roteiro situa nessa etapa. O [cenário 08](cenarios/08.md) e o [cenário 09](cenarios/09.md) tratam do artefato único e dos ambientes, relacionados à implantação automática do nível Intermediário. O [cenário 20](cenarios/20.md) completa os cenários 06 a 08 com o inventário, a varredura e a atestação da imagem publicada, conferidos antes de promover e de implantar. Pelo mesmo motivo dos cenários 06 e 07, o repositório o agrupa no nível Intermediário, embora o modelo situe os testes de segurança automatizados no nível Avançado. O [cenário 15](cenarios/15.md) descreve em código a infraestrutura AWS desses ambientes e a aplica pela esteira, contra um emulador. Ele fica no mesmo grupo porque a implantação sem passos manuais pressupõe ambientes que possam ser recriados a partir do código. O número 15 segue a ordem em que o cenário foi acrescentado ao roteiro, e não o nível. O [cenário 16](cenarios/16.md) publica a aplicação web nos *buckets* desses ambientes, com uma única compilação e a configuração lida dos parâmetros, o que estende o artefato único do cenário 08 aos arquivos estáticos. O [cenário 17](cenarios/17.md) leva a configuração e o segredo de cada ambiente do cenário 09 para o SSM Parameter Store e o Secrets Manager, de onde a própria API os lê ao subir. O [cenário 10](cenarios/10.md) e o [cenário 11](cenarios/11.md) tratam de implantação sem parada, que coincide com o nível Avançado de implantação. O [cenário 19](cenarios/19.md) dispara pela esteira testes de integração e um teste ponta a ponta no navegador contra a API real. Os testes de integração correspondem ao nível Intermediário do domínio de teste. O teste ponta a ponta faz o papel de teste de aceitação, do nível Avançado, e por isso o repositório agrupa o cenário nesse nível.

Os cenários 12 e 13 não têm correspondente direto nos domínios do modelo. O [cenário 12](cenarios/12.md) reaproveita a esteira entre sistemas. O [cenário 13](cenarios/13.md) mede a própria esteira, o que difere da inteligência contínua do modelo, voltada ao comportamento dos clientes. O [cenário 18](cenarios/18.md) instrumenta a API com OpenTelemetry e faz o canário do cenário 11 decidir pela taxa de erro lida das métricas. A contagem de requisições e os registros de uso que ele produz correspondem ao nível Fundacional do domínio de inteligência contínua. O repositório o agrupa no nível Avançado por servir à implantação canário. O [cenário 14](cenarios/14.md) aplica a biblioteca a um sistema existente. O nível Especialista do repositório indica o último estágio do roteiro e não se refere ao uso de inteligência artificial que o modelo associa ao mesmo nome.

O [cenário 21](cenarios/21.md) trata do domínio de planejamento. Uma falha da esteira na `main` abre uma *issue* no *backlog* sem digitação, e a próxima execução bem-sucedida a fecha, o que coincide com o nível Intermediário do modelo nesse domínio. Os níveis seguintes do planejamento e o domínio de inteligência dependem de dados de uso real, que ficam fora do que um repositório de exemplo consegue demonstrar. O cenário 18 cobre apenas a base técnica da inteligência, que é medir as requisições e registrar o uso, e o comportamento dos clientes não é trabalhado diretamente. A [autoavaliação](autoavaliacao.md) cobre os cinco domínios, com uma tabela de evidências para cada um.

## Fontes

A descrição dos níveis e dos domínios segue a publicação original do NISI, citada na página [Modelo de maturidade C3DM](modelo-c3dm.md#fontes). A página [Bibliografia](referencia/bibliografia.md) lista as demais referências.
