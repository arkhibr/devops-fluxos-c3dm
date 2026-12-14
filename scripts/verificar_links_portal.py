"""Confere os links e arquivos do portal gerado: o Zensical não valida links no modo estrito.

Uso: python scripts/verificar_links_portal.py <pasta do site> <prefixo do site_url>
"""

import re
import sys
from pathlib import Path

REFERENCIA = re.compile(r'(?:href|src)="([^"#?]+)[^"]*"')


def alvo_existe(alvo: Path) -> bool:
    return alvo.is_file() or (alvo / "index.html").is_file()


def main(raiz: Path, prefixo: str) -> int:
    quebrados = []
    for pagina in raiz.rglob("*.html"):
        for ref in REFERENCIA.findall(pagina.read_text(encoding="utf-8")):
            if ref.startswith(("http", "//", "mailto:", "data:")):
                continue
            if ref.startswith(prefixo):
                alvo = raiz / ref[len(prefixo):]
            elif ref.startswith("/"):
                alvo = raiz / ref.lstrip("/")
            else:
                alvo = (pagina.parent / ref).resolve()
            if not alvo_existe(alvo):
                quebrados.append(f"{pagina.relative_to(raiz)}: {ref}")
    for item in sorted(set(quebrados)):
        print(f"link quebrado: {item}")
    return 1 if quebrados else 0


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1]).resolve(), sys.argv[2]))
