"""Gera o site estático em dist/: `uv run build`.

Fontes:
- conteudo/biblioteca.yaml   catálogo dos 66 livros (ordem e categorias)
- conteudo/livros/<slug>.yaml conteúdo de cada guia
- templates/*.html            templates Jinja2
- assets/                     copiado como está
"""

import shutil
import sys
from pathlib import Path

import yaml
from jinja2 import Environment, FileSystemLoader, StrictUndefined

from panorama import SITE_ROOT

CONTEUDO = SITE_ROOT / "conteudo"
TEMPLATES = SITE_ROOT / "templates"
ASSETS = SITE_ROOT / "assets"
DIST = SITE_ROOT / "dist"

FONTES = (CONTEUDO, TEMPLATES, ASSETS)

RODAPE_PADRAO = (
    "Material de estudo para revisão pessoal. Os eventos e argumentos foram resumidos "
    "com as próprias palavras deste guia — para o texto exato, consulte sua Bíblia na "
    "referência indicada em cada item."
)

# Largura do container de cada tipo de seção (ver CLAUDE.md).
LARGURAS = {"esboco": "wrap", "viagens": "wrap-wide", "pessoas": "wrap-wide"}
PAPEIS = {"jerusalem", "mission", "supporting", "antagonist"}
FASES = {"p1", "p2", "p3"}


class ErroConteudo(Exception):
    """Erro de conteúdo com indicação do arquivo e do campo."""


def _ler_yaml(path: Path):
    try:
        return yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as e:
        raise ErroConteudo(f"{path.relative_to(SITE_ROOT).as_posix()}: YAML inválido\n{e}") from None


class Validador:
    """Confere campos obrigatórios e valores permitidos, juntando todos os erros."""

    def __init__(self, arquivo: str):
        self.arquivo = arquivo
        self.erros: list[str] = []

    def erro(self, onde: str, msg: str):
        self.erros.append(f"{self.arquivo} → {onde}: {msg}")

    def texto(self, obj, chave: str, onde: str, obrigatorio=True):
        valor = obj.get(chave) if isinstance(obj, dict) else None
        if valor is None or (isinstance(valor, str) and not valor.strip()):
            if obrigatorio:
                self.erro(onde, f'falta "{chave}"')
            return
        if not isinstance(valor, (str, int, float)):
            self.erro(onde, f'"{chave}" deveria ser texto')
        else:
            obj[chave] = str(valor)

    def lista(self, obj, chave: str, onde: str, minimo=1) -> list:
        valor = obj.get(chave) if isinstance(obj, dict) else None
        if not isinstance(valor, list) or len(valor) < minimo:
            self.erro(onde, f'"{chave}" deveria ser uma lista com pelo menos {minimo} item(ns)')
            return []
        for i, item in enumerate(valor):
            if not isinstance(item, (dict, str)):
                self.erro(f"{onde}.{chave}[{i}]", "formato inválido")
        return valor

    def campos(self, obj, onde: str, obrigatorios=(), opcionais=()):
        if not isinstance(obj, dict):
            self.erro(onde, "deveria ser um objeto (chave: valor)")
            return
        for k in obrigatorios:
            self.texto(obj, k, onde)
        for k in opcionais:
            self.texto(obj, k, onde, obrigatorio=False)
        extras = set(obj) - set(obrigatorios) - set(opcionais)
        return extras


def validar_livro(livro, arquivo: str):
    v = Validador(arquivo)
    if not isinstance(livro, dict):
        raise ErroConteudo(f"{arquivo}: o arquivo deveria conter um objeto YAML")

    for k in ("nome", "kicker", "lede"):
        v.texto(livro, k, "raiz")
    v.texto(livro, "rodape", "raiz", obrigatorio=False)

    stats = v.lista(livro, "stats", "raiz")
    if stats and len(stats) != 4:
        v.erro("stats", f"o padrão são 4 stats (encontrados {len(stats)})")
    for i, s in enumerate(stats):
        v.campos(s, f"stats[{i}]", ("n", "l"))

    pan = livro.get("panorama")
    if not isinstance(pan, dict):
        v.erro("raiz", 'falta "panorama"')
    else:
        cards = v.lista(pan, "cards", "panorama")
        if cards and len(cards) != 6:
            v.erro("panorama.cards", f"o padrão são 6 cards (encontrados {len(cards)})")
        for i, c in enumerate(cards):
            v.campos(c, f"panorama.cards[{i}]", ("titulo", "texto"))
        v.campos(pan.get("tese"), "panorama.tese", ("texto", "ref"))
        divs = v.lista(pan, "divisoes", "panorama")
        if divs and len(divs) != 3:
            v.erro("panorama.divisoes", f"devem ser 3 divisões (p1, p2, p3); encontradas {len(divs)}")
        for i, d in enumerate(divs):
            v.campos(d, f"panorama.divisoes[{i}]", ("cap", "titulo", "texto"))

    ids = {"panorama"}
    for i, s in enumerate(v.lista(livro, "secoes", "raiz", minimo=0)):
        onde = f"secoes[{i}]"
        v.campos(s, onde, ("id", "tag", "titulo", "tipo"), ("nav", "intro"))
        if not isinstance(s, dict):
            continue
        onde = f"secoes[{i}] ({s.get('id')})"
        if s.get("id") in ids:
            v.erro(onde, f'id repetido "{s.get("id")}"')
        ids.add(s.get("id"))
        tipo = s.get("tipo")
        if tipo == "esboco":
            for j, b in enumerate(v.lista(s, "blocos", onde)):
                v.campos(b, f"{onde}.blocos[{j}]", ("cap", "titulo"))
                for k, it in enumerate(v.lista(b, "itens", f"{onde}.blocos[{j}]")):
                    w = f"{onde}.blocos[{j}].itens[{k}]"
                    v.campos(it, w, ("titulo", "texto", "ref"), ("fase",))
                    fase = it.get("fase") if isinstance(it, dict) else None
                    if fase is None and j >= 3:
                        v.erro(w, 'bloco além do 3º: informe "fase" (p1, p2 ou p3)')
                    if fase is not None and fase not in FASES:
                        v.erro(w, f'fase "{fase}" inválida (use p1, p2 ou p3)')
        elif tipo == "viagens":
            viagens = v.lista(s, "viagens", onde)
            if len(viagens) > 4:
                v.erro(onde, "no máximo 4 viagens (classes j1–j4)")
            for j, vi in enumerate(viagens):
                w = f"{onde}.viagens[{j}]"
                v.campos(vi, w, ("titulo", "ref"))
                for k, parada in enumerate(v.lista(vi, "rota", w, minimo=2)):
                    if not isinstance(parada, str):
                        v.erro(f"{w}.rota[{k}]", "deveria ser texto")
                for k, p in enumerate(v.lista(vi, "paradas", w)):
                    v.campos(p, f"{w}.paradas[{k}]", ("texto", "ref"), ("local",))
        elif tipo == "pessoas":
            for j, p in enumerate(v.lista(s, "pessoas", onde)):
                w = f"{onde}.pessoas[{j}]"
                v.campos(p, w, ("nome", "funcao", "texto", "ref"), ("papel",))
                if isinstance(p, dict):
                    if p.get("papel") is not None and p["papel"] not in PAPEIS:
                        v.erro(w, f'papel "{p["papel"]}" inválido (use {", ".join(sorted(PAPEIS))})')
                    if "destaque" in p and not isinstance(p["destaque"], bool):
                        v.erro(w, '"destaque" deveria ser true ou false')
        else:
            v.erro(onde, f'tipo "{tipo}" inválido (use {", ".join(LARGURAS)})')

    if v.erros:
        raise ErroConteudo("\n".join(v.erros))


def carregar_biblioteca():
    catalogo = _ler_yaml(CONTEUDO / "biblioteca.yaml")
    livros_dir = CONTEUDO / "livros"
    arquivos = {p.stem: p for p in livros_dir.glob("*.yaml")}
    slugs_catalogo = set()
    livros = []
    erros = []
    for t in catalogo:
        t["total"] = 0
        for cat in t["categorias"]:
            for b in cat["livros"]:
                b["slug"] = str(b["slug"])
                if b["slug"] in slugs_catalogo:
                    erros.append(f'biblioteca.yaml: slug repetido "{b["slug"]}"')
                slugs_catalogo.add(b["slug"])
                b["disponivel"] = b["slug"] in arquivos
                t["total"] += 1
                if b["disponivel"]:
                    arquivo = arquivos[b["slug"]].relative_to(SITE_ROOT).as_posix()
                    dados = _ler_yaml(arquivos[b["slug"]])
                    try:
                        validar_livro(dados, arquivo)
                    except ErroConteudo as e:
                        erros.append(str(e))
                        continue
                    if dados["nome"] != b["nome"]:
                        erros.append(f'{arquivo}: nome "{dados["nome"]}" difere do catálogo ("{b["nome"]}")')
                    livros.append((b["slug"], dados))
    for slug in sorted(set(arquivos) - slugs_catalogo):
        erros.append(f"conteudo/livros/{slug}.yaml: slug não existe em biblioteca.yaml")
    if erros:
        raise ErroConteudo("\n".join(erros))
    return catalogo, livros


def build(destino: Path = DIST, silencioso=False) -> int:
    """Gera o site em `destino`. Retorna o nº de guias gerados."""
    catalogo, livros = carregar_biblioteca()
    env = Environment(
        loader=FileSystemLoader(TEMPLATES),
        autoescape=True,
        undefined=StrictUndefined,
        trim_blocks=True,
        lstrip_blocks=True,
        keep_trailing_newline=True,
    )
    total = sum(t["total"] for t in catalogo)

    # Gera tudo numa pasta temporária e só então troca, para não deixar
    # dist/ pela metade se algum template falhar.
    tmp = destino.with_name(destino.name + ".tmp")
    if tmp.exists():
        shutil.rmtree(tmp)
    (tmp / "livros").mkdir(parents=True)
    shutil.copytree(ASSETS, tmp / "assets")

    pagina_livro = env.get_template("livro.html")
    for slug, dados in livros:
        dados.setdefault("rodape", None)
        for s in dados.get("secoes") or []:
            s.setdefault("nav", None)
            s.setdefault("intro", None)
            for b in s.get("blocos", []):
                for it in b["itens"]:
                    it.setdefault("fase", None)
            for vi in s.get("viagens", []):
                for p in vi["paradas"]:
                    p.setdefault("local", None)
            for p in s.get("pessoas", []):
                p.setdefault("papel", None)
                p.setdefault("destaque", False)
        dados.setdefault("secoes", [])
        html = pagina_livro.render(livro=dados, raiz="../", larguras=LARGURAS, rodape_padrao=RODAPE_PADRAO)
        (tmp / "livros" / f"{slug}.html").write_text(html, encoding="utf-8")

    index = env.get_template("index.html").render(
        testamentos=catalogo, disponiveis=len(livros), total=total, raiz=""
    )
    (tmp / "index.html").write_text(index, encoding="utf-8")

    if destino.exists():
        shutil.rmtree(destino)
    tmp.rename(destino)
    if not silencioso:
        print(f"Site gerado em {destino.relative_to(SITE_ROOT)}/ · {len(livros)}/{total} livros disponíveis")
    return len(livros)


def mtime_fontes() -> float:
    """Maior data de modificação entre as fontes (para rebuild automático)."""
    return max((p.stat().st_mtime for d in FONTES for p in d.rglob("*") if p.is_file()), default=0)


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    try:
        build()
    except ErroConteudo as e:
        print(f"Erro no conteúdo:\n{e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
