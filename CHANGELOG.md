# Changelog

## [2.0.0](https://github.com/arkhibr/devops-fluxos-c3dm/compare/v1.1.0...v2.0.0) (2026-12-01)


### ⚠ BREAKING CHANGES

* **12:** biblioteca de workflows reutilizáveis ([#18](https://github.com/arkhibr/devops-fluxos-c3dm/issues/18))

### Features

* **01:** títulos convencionais e versionamento com release-please ([8ceca16](https://github.com/arkhibr/devops-fluxos-c3dm/commit/8ceca16c6a5f650ae3970aaef3fe22b8033dd844))
* **01:** tornar visível a release pendente quando o PR de release é bloqueado ([#46](https://github.com/arkhibr/devops-fluxos-c3dm/issues/46)) ([5134b6a](https://github.com/arkhibr/devops-fluxos-c3dm/commit/5134b6a77899cc07cb6aadb7dd27bc3069331fbe))
* **02:** ruleset versionado do main e modelo de pull request ([5a961a4](https://github.com/arkhibr/devops-fluxos-c3dm/commit/5a961a46cd9f031efd451ecb35871eccc0ce849d))
* **03:** esteira de CI da API .NET com limite de cobertura ([#3](https://github.com/arkhibr/devops-fluxos-c3dm/issues/3)) ([5453df5](https://github.com/arkhibr/devops-fluxos-c3dm/commit/5453df5c00fdf5ea1f7f960fd42db3fb817a0cb2))
* **04:** esteira de CI da aplicação React ([#4](https://github.com/arkhibr/devops-fluxos-c3dm/issues/4)) ([22be7f9](https://github.com/arkhibr/devops-fluxos-c3dm/commit/22be7f9bce4998f6db44247d69009ef0551dd4a2))
* **05:** teste e lint da própria esteira ([#5](https://github.com/arkhibr/devops-fluxos-c3dm/issues/5)) ([1f1c760](https://github.com/arkhibr/devops-fluxos-c3dm/commit/1f1c7601687a0fc53c77b9c29071a524f96ee77a))
* **05:** testes estruturais de workflow e esteira do repositório ([ad15472](https://github.com/arkhibr/devops-fluxos-c3dm/commit/ad154729e5534bc010bac52d9b97b5e1a462a716))
* **06:** SAST, SCA e varredura de segredos com fixtures que devem reprovar ([#6](https://github.com/arkhibr/devops-fluxos-c3dm/issues/6)) ([4f3b220](https://github.com/arkhibr/devops-fluxos-c3dm/commit/4f3b220a755cebbf81c5942908454d40ff0e3106))
* **07:** DAST com ZAP baseline contra a API em execução ([#8](https://github.com/arkhibr/devops-fluxos-c3dm/issues/8)) ([3aceac4](https://github.com/arkhibr/devops-fluxos-c3dm/commit/3aceac4d4d51d4ac6565be140ded5b415b5be7d1))
* **08:** imagem construída uma vez e promovida por tag ([#9](https://github.com/arkhibr/devops-fluxos-c3dm/issues/9)) ([c4ade35](https://github.com/arkhibr/devops-fluxos-c3dm/commit/c4ade355e99993d41d040f2862fa2fc8a7a6d252))
* **09:** ambientes de homologação e produção com variáveis e segredos ([#12](https://github.com/arkhibr/devops-fluxos-c3dm/issues/12)) ([0b6e109](https://github.com/arkhibr/devops-fluxos-c3dm/commit/0b6e10996487099b49addb702fff1f1f06f73494))
* **10:** implantação blue-green com reversão automática ([#13](https://github.com/arkhibr/devops-fluxos-c3dm/issues/13)) ([4048007](https://github.com/arkhibr/devops-fluxos-c3dm/commit/40480072eb28d66a3f736b79d78ea599befb5cdf))
* **11:** implantação canário com análise de proporção e erros ([#14](https://github.com/arkhibr/devops-fluxos-c3dm/issues/14)) ([27ed8c4](https://github.com/arkhibr/devops-fluxos-c3dm/commit/27ed8c45c5321f2c97ba7f8b4515b667749bdeb1))
* **12:** biblioteca de workflows reutilizáveis ([#18](https://github.com/arkhibr/devops-fluxos-c3dm/issues/18)) ([a482ad5](https://github.com/arkhibr/devops-fluxos-c3dm/commit/a482ad5c2d942bf027536003f14986e736c0fbc7))
* **13:** métricas DORA e de esteira pela API do GitHub ([#16](https://github.com/arkhibr/devops-fluxos-c3dm/issues/16)) ([07bd8f1](https://github.com/arkhibr/devops-fluxos-c3dm/commit/07bd8f1f5ba64bc89eb1b652aa270a0b2c1e76b3))
* **15:** infraestrutura como código para a AWS com Terraform e Moto ([#51](https://github.com/arkhibr/devops-fluxos-c3dm/issues/51)) ([1c02757](https://github.com/arkhibr/devops-fluxos-c3dm/commit/1c02757e1210b5568407f1dd6535d7bf08d9c63c))
* **16:** publicação do front-end em S3 por ambiente, com o mesmo artefato ([#54](https://github.com/arkhibr/devops-fluxos-c3dm/issues/54)) ([65f23ca](https://github.com/arkhibr/devops-fluxos-c3dm/commit/65f23cad019fa8361fb48ecdd5c6e2a6e7fb6811))
* **17:** configuração e segredos da AWS com SSM e Secrets Manager ([#55](https://github.com/arkhibr/devops-fluxos-c3dm/issues/55)) ([9dfaebf](https://github.com/arkhibr/devops-fluxos-c3dm/commit/9dfaebf4c99cb3ad21638fd247ddaf0372eee6f0))
* **18:** observabilidade mínima com OpenTelemetry e taxa de erro no canário ([#50](https://github.com/arkhibr/devops-fluxos-c3dm/issues/50)) ([ce04289](https://github.com/arkhibr/devops-fluxos-c3dm/commit/ce04289efee36a540bf0158edfdf41563ddf22d8))
* **19:** testes de integração e ponta a ponta contra a API e a web em execução ([#49](https://github.com/arkhibr/devops-fluxos-c3dm/issues/49)) ([590b5ce](https://github.com/arkhibr/devops-fluxos-c3dm/commit/590b5ce9f3986a57df0de636da38a8f8cde35ec5))
* **20:** SBOM, varredura e atestação da imagem antes de promover e implantar ([#52](https://github.com/arkhibr/devops-fluxos-c3dm/issues/52)) ([e00519f](https://github.com/arkhibr/devops-fluxos-c3dm/commit/e00519fb411bee668935befe63f1ac187a8505ce))
* **21:** falha da esteira na main abre item no backlog sem digitação ([#53](https://github.com/arkhibr/devops-fluxos-c3dm/issues/53)) ([f149126](https://github.com/arkhibr/devops-fluxos-c3dm/commit/f1491263bd6025c51962ee4c0e13d85ec68eb74b))
* **api:** aplicação mínima com versão por ambiente e cabeçalhos de segurança ([2697b18](https://github.com/arkhibr/devops-fluxos-c3dm/commit/2697b18f35d3e67695eedb2bbdffd5413c778267))
* **portal:** portal MkDocs com trilha C3DM e autoavaliação ([a6a57c8](https://github.com/arkhibr/devops-fluxos-c3dm/commit/a6a57c82a5c1aa53ac7a7e35f33f8587bab34f09))
* **web:** aplicação mínima que consulta a versão da API ([4cc3009](https://github.com/arkhibr/devops-fluxos-c3dm/commit/4cc3009871cd4e9acf8e0d28ca63324acb2b4d15))


### Bug Fixes

* **01:** versão inicial 1.0.0, permissão de issues, guarda da tag móvel e pré-requisitos do squash ([a268eba](https://github.com/arkhibr/devops-fluxos-c3dm/commit/a268ebabec725c2a1a52ecdd7531b6059408813a))
* **05:** endurece regras de escrita em pull request e cobre violações com testes negativos ([716d2f5](https://github.com/arkhibr/devops-fluxos-c3dm/commit/716d2f53fa93f65150a24350a86b2b1a0dff18d4))
* **06:** lockfile dos fixtures fora do grafo de dependências ([#7](https://github.com/arkhibr/devops-fluxos-c3dm/issues/7)) ([2373691](https://github.com/arkhibr/devops-fluxos-c3dm/commit/2373691bb70846a1633682a7d00d018c983525b3))
* **08:** exceção do Gitleaks por linha e grupo de concorrência próprio da promoção ([#11](https://github.com/arkhibr/devops-fluxos-c3dm/issues/11)) ([0a18404](https://github.com/arkhibr/devops-fluxos-c3dm/commit/0a18404fcf66a1d9b497d9ca027ecdd8514bc53b))
* **08:** teste sem nome de imagem que o Gitleaks lê como chave de API ([#10](https://github.com/arkhibr/devops-fluxos-c3dm/issues/10)) ([149d08d](https://github.com/arkhibr/devops-fluxos-c3dm/commit/149d08d00f7137bc6383458ddcf19bd049b5968c))
* **09:** implantar pela tag promovida nos cenários 09, 10 e 11 ([#30](https://github.com/arkhibr/devops-fluxos-c3dm/issues/30)) ([a5cc57d](https://github.com/arkhibr/devops-fluxos-c3dm/commit/a5cc57d16ab3ccbf858374b09dcba56407562f11))
* **11:** espera o roteador estabilizar antes de amostrar as requisições ([#15](https://github.com/arkhibr/devops-fluxos-c3dm/issues/15)) ([17186d5](https://github.com/arkhibr/devops-fluxos-c3dm/commit/17186d588e3463f55682e2c0d64387117133daae))
* **12:** corrige filtros de paths e entradas da biblioteca reutilizável ([#20](https://github.com/arkhibr/devops-fluxos-c3dm/issues/20)) ([f3a9d3a](https://github.com/arkhibr/devops-fluxos-c3dm/commit/f3a9d3a6ea37f4a9c838edc96abca36c64adcba6))
* **portal:** níveis do repositório explícitos, tabela de cenários por nível e ressalvas de fonte ([91d55c4](https://github.com/arkhibr/devops-fluxos-c3dm/commit/91d55c4fc2dd902a695c1097e79dac569d8d139f))
* **portal:** nomes das métricas da edição 2024, origem dos cenários 06 e 07 e ajustes de glossário ([911a2e6](https://github.com/arkhibr/devops-fluxos-c3dm/commit/911a2e6e9090d83bbc6ecb1c2a7198fd0384afd0))
* revisão final do portal e do repositório ([#23](https://github.com/arkhibr/devops-fluxos-c3dm/issues/23)) ([836836b](https://github.com/arkhibr/devops-fluxos-c3dm/commit/836836b4d5d21e0aacec87be45c7179476da581a))

## [1.1.0](https://github.com/arkhibr/devops-fluxos-c3dm/compare/v1.0.1...v1.1.0) (2026-12-01)

### Features

* **01:** tornar visível a release pendente quando o PR de release é bloqueado ([#46](https://github.com/arkhibr/devops-fluxos-c3dm/issues/46)) ([5134b6a](https://github.com/arkhibr/devops-fluxos-c3dm/commit/5134b6a77899cc07cb6aadb7dd27bc3069331fbe))
* **15:** infraestrutura como código para a AWS com Terraform e Moto ([#51](https://github.com/arkhibr/devops-fluxos-c3dm/issues/51)) ([1c02757](https://github.com/arkhibr/devops-fluxos-c3dm/commit/1c02757e1210b5568407f1dd6535d7bf08d9c63c))
* **16:** publicação do front-end em S3 por ambiente, com o mesmo artefato ([#54](https://github.com/arkhibr/devops-fluxos-c3dm/issues/54)) ([65f23ca](https://github.com/arkhibr/devops-fluxos-c3dm/commit/65f23cad019fa8361fb48ecdd5c6e2a6e7fb6811))
* **17:** configuração e segredos da AWS com SSM e Secrets Manager ([#55](https://github.com/arkhibr/devops-fluxos-c3dm/issues/55)) ([9dfaebf](https://github.com/arkhibr/devops-fluxos-c3dm/commit/9dfaebf4c99cb3ad21638fd247ddaf0372eee6f0))
* **18:** observabilidade mínima com OpenTelemetry e taxa de erro no canário ([#50](https://github.com/arkhibr/devops-fluxos-c3dm/issues/50)) ([ce04289](https://github.com/arkhibr/devops-fluxos-c3dm/commit/ce04289efee36a540bf0158edfdf41563ddf22d8))
* **19:** testes de integração e ponta a ponta contra a API e a web em execução ([#49](https://github.com/arkhibr/devops-fluxos-c3dm/issues/49)) ([590b5ce](https://github.com/arkhibr/devops-fluxos-c3dm/commit/590b5ce9f3986a57df0de636da38a8f8cde35ec5))
* **20:** SBOM, varredura e atestação da imagem antes de promover e implantar ([#52](https://github.com/arkhibr/devops-fluxos-c3dm/issues/52)) ([e00519f](https://github.com/arkhibr/devops-fluxos-c3dm/commit/e00519fb411bee668935befe63f1ac187a8505ce))
* **21:** falha da esteira na main abre item no backlog sem digitação ([#53](https://github.com/arkhibr/devops-fluxos-c3dm/issues/53)) ([f149126](https://github.com/arkhibr/devops-fluxos-c3dm/commit/f1491263bd6025c51962ee4c0e13d85ec68eb74b))

### Bug Fixes

* revisão final do portal e do repositório ([#23](https://github.com/arkhibr/devops-fluxos-c3dm/issues/23)) ([836836b](https://github.com/arkhibr/devops-fluxos-c3dm/commit/836836b4d5d21e0aacec87be45c7179476da581a))
* **09:** implantar pela tag promovida nos cenários 09, 10 e 11 ([#30](https://github.com/arkhibr/devops-fluxos-c3dm/issues/30)) ([a5cc57d](https://github.com/arkhibr/devops-fluxos-c3dm/commit/a5cc57d16ab3ccbf858374b09dcba56407562f11))

## [1.0.1](https://github.com/arkhibr/devops-fluxos-c3dm/compare/v1.0.0...v1.0.1) (2026-11-23)

### Bug Fixes

* **12:** corrige filtros de paths e entradas da biblioteca reutilizável ([#20](https://github.com/arkhibr/devops-fluxos-c3dm/issues/20)) ([f3a9d3a](https://github.com/arkhibr/devops-fluxos-c3dm/commit/f3a9d3a6ea37f4a9c838edc96abca36c64adcba6))

## 1.0.0 (2026-11-23)

### ⚠ BREAKING CHANGES

* **12:** biblioteca de workflows reutilizáveis ([#18](https://github.com/arkhibr/devops-fluxos-c3dm/issues/18)) ([a482ad5](https://github.com/arkhibr/devops-fluxos-c3dm/commit/a482ad5c2d942bf027536003f14986e736c0fbc7))

### Features

* **01:** títulos convencionais e versionamento com release-please ([8ceca16](https://github.com/arkhibr/devops-fluxos-c3dm/commit/8ceca16c6a5f650ae3970aaef3fe22b8033dd844))
* **02:** ruleset versionado do main e modelo de pull request ([5a961a4](https://github.com/arkhibr/devops-fluxos-c3dm/commit/5a961a46cd9f031efd451ecb35871eccc0ce849d))
* **03:** esteira de CI da API .NET com limite de cobertura ([#3](https://github.com/arkhibr/devops-fluxos-c3dm/issues/3)) ([5453df5](https://github.com/arkhibr/devops-fluxos-c3dm/commit/5453df5c00fdf5ea1f7f960fd42db3fb817a0cb2))
* **04:** esteira de CI da aplicação React ([#4](https://github.com/arkhibr/devops-fluxos-c3dm/issues/4)) ([22be7f9](https://github.com/arkhibr/devops-fluxos-c3dm/commit/22be7f9bce4998f6db44247d69009ef0551dd4a2))
* **05:** teste e lint da própria esteira ([#5](https://github.com/arkhibr/devops-fluxos-c3dm/issues/5)) ([1f1c760](https://github.com/arkhibr/devops-fluxos-c3dm/commit/1f1c7601687a0fc53c77b9c29071a524f96ee77a))
* **05:** testes estruturais de workflow e esteira do repositório ([ad15472](https://github.com/arkhibr/devops-fluxos-c3dm/commit/ad154729e5534bc010bac52d9b97b5e1a462a716))
* **06:** SAST, SCA e varredura de segredos com fixtures que devem reprovar ([#6](https://github.com/arkhibr/devops-fluxos-c3dm/issues/6)) ([4f3b220](https://github.com/arkhibr/devops-fluxos-c3dm/commit/4f3b220a755cebbf81c5942908454d40ff0e3106))
* **07:** DAST com ZAP baseline contra a API em execução ([#8](https://github.com/arkhibr/devops-fluxos-c3dm/issues/8)) ([3aceac4](https://github.com/arkhibr/devops-fluxos-c3dm/commit/3aceac4d4d51d4ac6565be140ded5b415b5be7d1))
* **08:** imagem construída uma vez e promovida por tag ([#9](https://github.com/arkhibr/devops-fluxos-c3dm/issues/9)) ([c4ade35](https://github.com/arkhibr/devops-fluxos-c3dm/commit/c4ade355e99993d41d040f2862fa2fc8a7a6d252))
* **09:** ambientes de homologação e produção com variáveis e segredos ([#12](https://github.com/arkhibr/devops-fluxos-c3dm/issues/12)) ([0b6e109](https://github.com/arkhibr/devops-fluxos-c3dm/commit/0b6e10996487099b49addb702fff1f1f06f73494))
* **10:** implantação blue-green com reversão automática ([#13](https://github.com/arkhibr/devops-fluxos-c3dm/issues/13)) ([4048007](https://github.com/arkhibr/devops-fluxos-c3dm/commit/40480072eb28d66a3f736b79d78ea599befb5cdf))
* **11:** implantação canário com análise de proporção e erros ([#14](https://github.com/arkhibr/devops-fluxos-c3dm/issues/14)) ([27ed8c4](https://github.com/arkhibr/devops-fluxos-c3dm/commit/27ed8c45c5321f2c97ba7f8b4515b667749bdeb1))
* **12:** biblioteca de workflows reutilizáveis ([#18](https://github.com/arkhibr/devops-fluxos-c3dm/issues/18)) ([a482ad5](https://github.com/arkhibr/devops-fluxos-c3dm/commit/a482ad5c2d942bf027536003f14986e736c0fbc7))
* **13:** métricas DORA e de esteira pela API do GitHub ([#16](https://github.com/arkhibr/devops-fluxos-c3dm/issues/16)) ([07bd8f1](https://github.com/arkhibr/devops-fluxos-c3dm/commit/07bd8f1f5ba64bc89eb1b652aa270a0b2c1e76b3))
* **api:** aplicação mínima com versão por ambiente e cabeçalhos de segurança ([2697b18](https://github.com/arkhibr/devops-fluxos-c3dm/commit/2697b18f35d3e67695eedb2bbdffd5413c778267))
* **portal:** portal MkDocs com trilha C3DM e autoavaliação ([a6a57c8](https://github.com/arkhibr/devops-fluxos-c3dm/commit/a6a57c82a5c1aa53ac7a7e35f33f8587bab34f09))
* **web:** aplicação mínima que consulta a versão da API ([4cc3009](https://github.com/arkhibr/devops-fluxos-c3dm/commit/4cc3009871cd4e9acf8e0d28ca63324acb2b4d15))

### Bug Fixes

* **01:** versão inicial 1.0.0, permissão de issues, guarda da tag móvel e pré-requisitos do squash ([a268eba](https://github.com/arkhibr/devops-fluxos-c3dm/commit/a268ebabec725c2a1a52ecdd7531b6059408813a))
* **05:** endurece regras de escrita em pull request e cobre violações com testes negativos ([716d2f5](https://github.com/arkhibr/devops-fluxos-c3dm/commit/716d2f53fa93f65150a24350a86b2b1a0dff18d4))
* **06:** lockfile dos fixtures fora do grafo de dependências ([#7](https://github.com/arkhibr/devops-fluxos-c3dm/issues/7)) ([2373691](https://github.com/arkhibr/devops-fluxos-c3dm/commit/2373691bb70846a1633682a7d00d018c983525b3))
* **08:** exceção do Gitleaks por linha e grupo de concorrência próprio da promoção ([#11](https://github.com/arkhibr/devops-fluxos-c3dm/issues/11)) ([0a18404](https://github.com/arkhibr/devops-fluxos-c3dm/commit/0a18404fcf66a1d9b497d9ca027ecdd8514bc53b))
* **08:** teste sem nome de imagem que o Gitleaks lê como chave de API ([#10](https://github.com/arkhibr/devops-fluxos-c3dm/issues/10)) ([149d08d](https://github.com/arkhibr/devops-fluxos-c3dm/commit/149d08d00f7137bc6383458ddcf19bd049b5968c))
* **11:** espera o roteador estabilizar antes de amostrar as requisições ([#15](https://github.com/arkhibr/devops-fluxos-c3dm/issues/15)) ([17186d5](https://github.com/arkhibr/devops-fluxos-c3dm/commit/17186d588e3463f55682e2c0d64387117133daae))
* **portal:** nomes das métricas da edição 2024, origem dos cenários 06 e 07 e ajustes de glossário ([911a2e6](https://github.com/arkhibr/devops-fluxos-c3dm/commit/911a2e6e9090d83bbc6ecb1c2a7198fd0384afd0))
* **portal:** níveis do repositório explícitos, tabela de cenários por nível e ressalvas de fonte ([91d55c4](https://github.com/arkhibr/devops-fluxos-c3dm/commit/91d55c4fc2dd902a695c1097e79dac569d8d139f))
