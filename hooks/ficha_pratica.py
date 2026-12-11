"""Insere a ficha da prática logo abaixo do título de cada cenário do portal.

A ficha mostra a fase da trilha de adoção, o nível da prática e as práticas
relacionadas. O nível segue a fase: as fases 1 e 2 são básicas, as fases 3 e 4
são intermediárias e as fases 5 e 6 são avançadas, o que coloca a linha de corte
da primeira etapa de adoção entre os níveis intermediário e avançado.
"""

import re

FASES = {
    1: "Controle de versão e revisão",
    2: "Integração contínua e testes",
    3: "Segurança na esteira",
    4: "Artefato, ambientes e infraestrutura",
    5: "Liberação progressiva",
    6: "Medição e melhoria",
    0: "Grupo transversal",
}

NIVEIS = ["Básico", "Intermediário", "Avançado"]

TITULOS = {
    "01": "Versionamento semântico",
    "02": "Estratégia de branches",
    "03": "CI da API .NET",
    "04": "CI da aplicação React",
    "05": "Teste da esteira",
    "06": "Segurança estática",
    "07": "Segurança dinâmica",
    "08": "Artefato único",
    "09": "Ambientes",
    "10": "Blue-green",
    "11": "Canário",
    "12": "Biblioteca reutilizável",
    "13": "Métricas DORA",
    "14": "Sistema existente",
    "15": "Infraestrutura como código",
    "16": "Front-end em S3",
    "17": "Configuração e segredos da AWS",
    "18": "Observabilidade",
    "19": "Integração e ponta a ponta",
    "20": "Cadeia de suprimentos",
    "21": "Planejamento contínuo",
}

# cenário: (fase, nível de 1 a 3, práticas relacionadas)
FICHAS = {
    "01": (1, 1, ["02", "21"]),
    "02": (1, 1, ["01", "05", "09"]),
    "03": (2, 1, ["04", "12", "19"]),
    "04": (2, 1, ["03", "12", "16"]),
    "05": (2, 1, ["02", "12"]),
    "06": (3, 2, ["07", "08", "20"]),
    "07": (3, 2, ["06", "12", "02"]),
    "08": (4, 2, ["09", "20", "10"]),
    "09": (4, 2, ["08", "20", "10"]),
    "10": (5, 3, ["08", "11", "18"]),
    "11": (5, 3, ["18", "10", "08"]),
    "12": (0, 3, ["03", "14", "01"]),
    "13": (6, 3, ["10", "11", "21"]),
    "14": (0, 2, ["12", "02", "06"]),
    "15": (4, 2, ["16", "17", "09"]),
    "16": (4, 2, ["15", "09", "08"]),
    "17": (4, 2, ["15", "09", "16"]),
    "18": (5, 3, ["11", "10", "13"]),
    "19": (2, 1, ["03", "04", "02"]),
    "20": (4, 2, ["08", "09", "06"]),
    "21": (6, 3, ["01", "13"]),
}

PAGINA = re.compile(r"^cenarios/(\d{2})\.md$")


def montar_ficha(numero):
    fase, nivel, relacionadas = FICHAS[numero]
    marca_fase = "T" if fase == 0 else str(fase)
    rotulo_fase = FASES[fase] if fase == 0 else f"Fase {fase} · {FASES[fase]}"
    degraus = "".join(
        f'<span class="ficha-degrau{" ficha-degrau--ativo" if i + 1 == nivel else ""}'
        f'{" ficha-degrau--cheio" if i + 1 <= nivel else ""}">{nome}</span>'
        for i, nome in enumerate(NIVEIS)
    )
    links = " ".join(f"[{r} {TITULOS[r]}]({r}.md)" for r in relacionadas)
    return f"""
<div class="ficha-pratica" markdown>
<div class="ficha-cabecalho">Ficha da prática</div>
<div class="ficha-corpo" markdown>
<div class="ficha-bloco" markdown>
<div class="ficha-rotulo">Trilha de adoção</div>
<div class="ficha-fase" markdown><span class="ficha-fase-numero">{marca_fase}</span> [{rotulo_fase}](../trilha.md#fases-e-cenarios)</div>
</div>
<div class="ficha-bloco">
<div class="ficha-rotulo">Nível</div>
<div class="ficha-nivel" aria-label="Nível {NIVEIS[nivel - 1]}">{degraus}</div>
</div>
<div class="ficha-bloco" markdown>
<div class="ficha-rotulo">Práticas relacionadas</div>
<div class="ficha-relacionadas" markdown>{links}</div>
</div>
</div>
</div>
"""


def on_page_markdown(markdown, page, config, files):
    encontrado = PAGINA.match(page.file.src_uri)
    if not encontrado or encontrado.group(1) not in FICHAS:
        return markdown
    linhas = markdown.split("\n")
    for i, linha in enumerate(linhas):
        if linha.startswith("# "):
            linhas.insert(i + 1, montar_ficha(encontrado.group(1)))
            break
    return "\n".join(linhas)
