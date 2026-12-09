"""Verificador do site: `uv run check`.

Gera o site (o que já valida os YAMLs de conteudo/) e confere o resultado
em dist/:
- contador da hero (`X / 66`) bate com o nº de guias gerados;
- links internos e âncoras (#id) apontam para algo que existe;
- ids duplicados;
- páginas da raiz (biblioteca, linha do tempo, personagens, 404);
- esqueleto de cada guia (lang, título, CSS, hero com 4 stats, #panorama
  com 6 info-cards, thesis e 3 segmentos).

Sai com código 1 se houver erros (avisos não falham).
"""

import re
import sys
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

from panorama.build import BASE_PATH, DIST, ErroConteudo, build
from panorama.referencias import NAO_RECONHECIDAS

TOTAL_BOOKS = 66


class PageScan(HTMLParser):
    """Coleta ids, links, classes e o título de uma página."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.ids: list[str] = []
        self.links: list[str] = []
        self.stylesheets: list[str] = []
        self.recursos: list[str] = []  # favicon, fontes pré-carregadas, scripts
        self.classes: Counter[str] = Counter()
        self.lang: str | None = None
        self.title = ""
        self._in_title = False

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "html":
            self.lang = a.get("lang")
        if tag == "title":
            self._in_title = True
        if "id" in a:
            self.ids.append(a["id"])
        if tag == "a" and a.get("href"):
            self.links.append(a["href"])
        if tag == "link" and a.get("rel") == "stylesheet" and a.get("href"):
            self.stylesheets.append(a["href"])
        if tag == "link" and a.get("rel") in ("icon", "preload") and a.get("href"):
            self.recursos.append(a["href"])
        if tag == "script" and a.get("src"):
            self.recursos.append(a["src"])
        for cls in (a.get("class") or "").split():
            self.classes[cls] += 1

    def handle_endtag(self, tag):
        if tag == "title":
            self._in_title = False

    def handle_data(self, data):
        if self._in_title:
            self.title += data


def scan(path: Path) -> PageScan:
    p = PageScan()
    p.feed(path.read_text(encoding="utf-8"))
    return p


class Report:
    def __init__(self):
        self.errors: list[str] = []
        self.warnings: list[str] = []

    def error(self, where: str, msg: str):
        self.errors.append(f"{where}: {msg}")

    def warn(self, where: str, msg: str):
        self.warnings.append(f"{where}: {msg}")


def check_links(page: Path, scanned: PageScan, rep: Report, cache: dict[Path, PageScan]):
    rel = page.relative_to(DIST).as_posix()
    for d in [i for i, n in Counter(scanned.ids).items() if n > 1]:
        rep.error(rel, f'id duplicado "{d}"')
    for href in scanned.links + scanned.stylesheets + scanned.recursos:
        parts = urlsplit(href)
        if parts.scheme or parts.netloc or href.startswith(("mailto:", "javascript:")) or href == "#":
            continue
        if parts.path.startswith(BASE_PATH):  # link absoluto (página 404)
            target = (DIST / unquote(parts.path[len(BASE_PATH):])).resolve()
        elif parts.path.startswith("/"):
            rep.error(rel, f'link absoluto fora de {BASE_PATH}: "{href}"')
            continue
        else:
            target = (page.parent / unquote(parts.path)).resolve() if parts.path else page.resolve()
        if not target.exists():
            rep.error(rel, f'link quebrado "{href}"')
            continue
        if parts.fragment and target.suffix == ".html":
            tscan = cache.setdefault(target, scan(target))
            if parts.fragment not in tscan.ids:
                rep.error(rel, f'âncora inexistente "{href}"')


def check_guide(page: Path, s: PageScan, rep: Report):
    rel = page.relative_to(DIST).as_posix()
    if s.lang != "pt-BR":
        rep.error(rel, f'<html lang> deveria ser "pt-BR" (está "{s.lang}")')
    if "../assets/style.css" not in s.stylesheets:
        rep.error(rel, "não referencia ../assets/style.css")
    if "../index.html" not in s.links:
        rep.error(rel, 'sem link "← Biblioteca" (../index.html)')
    if "panorama" not in s.ids:
        rep.error(rel, "falta a seção #panorama")
    expected = {"hero": 1, "section-nav": 1, "stat": 4, "info-card": 6, "thesis": 1, "seg": 3}
    for cls, n in expected.items():
        if s.classes[cls] != n:
            rep.warn(rel, f"esperado {n}× .{cls}, encontrado {s.classes[cls]}")
    if s.classes["ref"] == 0:
        rep.warn(rel, "nenhuma referência bíblica (.ref)")


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        build(silencioso=True)
    except ErroConteudo as e:
        print(f"Erro no conteúdo:\n{e}")
        sys.exit(1)

    rep = Report()
    for r in sorted(NAO_RECONHECIDAS):
        rep.warn("referência sem link", r)
    cache: dict[Path, PageScan] = {}
    index = DIST / "index.html"
    paginas = sorted((DIST / "livros").glob("*.html"))

    index_scan = cache.setdefault(index.resolve(), scan(index))
    m = re.search(r'<span class="n">(\d+)\s*/\s*(\d+)</span>', index.read_text(encoding="utf-8"))
    if not m:
        rep.error("index.html", "contador da hero não encontrado")
    elif (int(m.group(1)), int(m.group(2))) != (len(paginas), TOTAL_BOOKS):
        rep.error("index.html", f"contador diz {m.group(1)} / {m.group(2)}, esperado {len(paginas)} / {TOTAL_BOOKS}")
    check_links(index, index_scan, rep, cache)

    raiz = [p for p in sorted(DIST.glob("*.html")) if p.name != "index.html"]
    for nome in ("linha-do-tempo.html", "personagens.html", "404.html"):
        if not (DIST / nome).exists():
            rep.error(nome, "página não gerada")
    for page in raiz:
        s = cache.setdefault(page.resolve(), scan(page))
        if s.lang != "pt-BR":
            rep.error(page.name, f'<html lang> deveria ser "pt-BR" (está "{s.lang}")')
        check_links(page, s, rep, cache)

    for page in paginas:
        s = cache.setdefault(page.resolve(), scan(page))
        check_guide(page, s, rep)
        check_links(page, s, rep, cache)

    for w in rep.warnings:
        print(f"  aviso  {w}")
    for e in rep.errors:
        print(f"  ERRO   {e}")
    print(
        f"\n{len(paginas)}/{TOTAL_BOOKS} livros disponíveis · "
        f"{len(paginas) + 1 + len(raiz)} páginas verificadas em dist/ · {len(rep.errors)} erro(s), {len(rep.warnings)} aviso(s)"
    )
    sys.exit(1 if rep.errors else 0)


if __name__ == "__main__":
    main()
