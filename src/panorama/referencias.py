"""Transforma referências bíblicas do conteúdo em links para o Logos (ref.ly).

"Atos 2:42-47; 3; 4:1-22" vira três links (Ac2.42-47, Ac3, Ac4.1-22) com o
texto original preservado (só o espaço depois de "," e ";" é padronizado). Um trecho sem livro herda o livro do anterior.
Trechos que não dá para interpretar (ex.: "Êxodo 1 – Deuteronômio 34")
ficam como texto e são anotados em NAO_RECONHECIDAS, para o `check` avisar.
"""

import re
import unicodedata

from jinja2 import pass_context
from markupsafe import Markup, escape

# Versão aberta pelos links: Almeida Revista e Atualizada (SBB) no Logos/biblia.com.
VERSAO = "bb-sbb-ra"
URL = "https://ref.ly/{ref};{versao}"

# Abreviações do Logos para cada livro, a partir do nome por extenso e da
# abreviação usada nos guias (sem acentos, espaços e pontos).
_LIVROS = {
    "Ge": "genesis gn", "Ex": "exodo ex", "Le": "levitico lv", "Nu": "numeros nm",
    "Dt": "deuteronomio dt", "Jos": "josue js", "Jdg": "juizes jz", "Ru": "rute rt",
    "1Sa": "1samuel 1sm", "2Sa": "2samuel 2sm", "1Ki": "1reis 1rs", "2Ki": "2reis 2rs",
    "1Ch": "1cronicas 1cr", "2Ch": "2cronicas 2cr", "Ezr": "esdras ed", "Ne": "neemias ne",
    "Es": "ester et", "Ps": "salmos salmo sl", "Pr": "proverbios pv",
    "Ec": "eclesiastes ec", "So": "cantaresdesalomao cantares ct", "Is": "isaias is",
    "Je": "jeremias jr", "La": "lamentacoes lm", "Eze": "ezequiel ez", "Da": "daniel dn",
    "Ho": "oseias os", "Joe": "joel jl", "Am": "amos am", "Ob": "obadias ob",
    "Jon": "jonas jn", "Mic": "miqueias mq", "Na": "naum na", "Hab": "habacuque hc",
    "Zep": "sofonias sf", "Hag": "ageu ag", "Zec": "zacarias zc", "Mal": "malaquias ml",
    "Mt": "mateus mt", "Mk": "marcos mc", "Lk": "lucas lc", "John": "joao jo",  # "Jn" o biblia.com lê como Jonas
    "Ac": "atos atosdosapostolos at", "Ro": "romanos rm", "1Co": "1corintios 1co",
    "2Co": "2corintios 2co", "Ga": "galatas gl", "Eph": "efesios ef",
    "Php": "filipenses fp fl", "Col": "colossenses cl", "1Th": "1tessalonicenses 1ts",
    "2Th": "2tessalonicenses 2ts", "1Ti": "1timoteo 1tm", "2Ti": "2timoteo 2tm",
    "Tt": "tito tt", "Phm": "filemom fm", "Heb": "hebreus hb", "Jas": "tiago tg",
    "1Pe": "1pedro 1pe", "2Pe": "2pedro 2pe", "1Jn": "1joao 1jo", "2Jn": "2joao 2jo",
    "3Jn": "3joao 3jo", "Jud": "judas jd", "Re": "apocalipse ap",
}
LIVROS = {nome: cod for cod, nomes in _LIVROS.items() for nome in nomes.split()}
# "Jó" sem acento colidiria com "Jo" (João): tratado antes de normalizar.
EXATOS = {"Jó": "Job"}

_TRECHO = re.compile(
    r"^(?P<livro>(?:[123]\s?)?[^\W\d][^\d]*?)?\s*(?P<spec>\d[\d:,\-–\s]*?)\s*$"
)

# Intervalo entre livros: "Êxodo 1 – Deuteronômio 34" → Ex1-Dt34
_ENTRE_LIVROS = re.compile(
    r"^(?P<l1>(?:[123]\s?)?[^\W\d][^\d]*?)\s*(?P<s1>\d[\d:]*)\s*[–-]\s*"
    r"(?P<l2>(?:[123]\s?)?[^\W\d][^\d]*?)\s*(?P<s2>\d[\d:]*)$"
)

NAO_RECONHECIDAS: set[str] = set()


def _normalizar(nome: str) -> str:
    s = unicodedata.normalize("NFKD", nome).encode("ascii", "ignore").decode()
    return re.sub(r"[\s.]", "", s.lower())


def codigo_livro(nome: str) -> str | None:
    nome = nome.strip()
    return EXATOS.get(nome) or LIVROS.get(_normalizar(nome))


def _link(trecho: str, livro_atual: str | None) -> tuple[str | None, str | None]:
    """Retorna (url, livro) de um trecho, ou (None, livro_atual) se não reconhecer."""
    m = _ENTRE_LIVROS.match(trecho)
    if m:
        l1, l2 = codigo_livro(m["l1"]), codigo_livro(m["l2"])
        if l1 and l2:
            ref = f'{l1}{m["s1"].replace(":", ".")}-{l2}{m["s2"].replace(":", ".")}'
            return URL.format(ref=ref, versao=VERSAO), l2
    m = _TRECHO.match(trecho)
    if not m:
        return None, livro_atual
    livro = codigo_livro(m["livro"]) if m["livro"] else livro_atual
    if not livro:
        return None, livro_atual
    spec = re.sub(r"\s", "", m["spec"]).replace("–", "-").replace(":", ".")
    return URL.format(ref=livro + spec, versao=VERSAO), livro


def linkar(ref: str) -> Markup:
    """Filtro Jinja `ref`: cada trecho separado por ";" ou "," vira um link.

    Depois de vírgula, um número sem ":" continua o capítulo anterior:
    "1 Jo 2:1, 12-14" → 1Jn2.1 e 1Jn2.12-14. Sem capítulo (livros de um só
    capítulo, como "Ob 3-4, 10-14"), vai como está.
    """
    trechos = []
    livro = None
    for trecho in ref.split(";"):
        pedacos = []
        cap = None
        for j, pedaco in enumerate(trecho.split(",")):
            texto = pedaco.strip()
            alvo = texto
            if j > 0 and cap and ":" not in texto and re.fullmatch(r"\d[\d\s\-–]*", texto):
                alvo = f"{cap}:{texto}"
            url, livro = _link(alvo, livro)
            caps = re.findall(r"(\d+):", alvo)
            if caps:
                cap = caps[-1]
            if url:
                pedacos.append(Markup('<a href="{}" target="_blank" rel="noopener">{}</a>').format(url, texto))
            else:
                NAO_RECONHECIDAS.add(texto if texto == ref.strip() else f"{texto}  (em “{ref}”)")
                pedacos.append(escape(texto))
        trechos.append(Markup(", ").join(pedacos))
    return Markup("; ").join(trechos)


# ---------------------------------------------------------------------------
# Referências no meio do texto: "Tiago, irmão de Jesus (At 15:13; Gl 1:19)."

_LIVRO_TXT = r"(?:[123]\s?)?[A-ZÀ-Ú][a-zà-ú]+(?:\s(?:de|dos)\s[A-ZÀ-Ú][a-zà-ú]+)?"
# Depois de vírgula, só número que não seja seguido de palavra ("15:16, 400 anos").
_SPEC_TXT = r"\d+(?::\d+)?(?:\s?[-–]\s?\d+(?::\d+)?)?(?:,\s?\d+(?:[-–]\d+)?(?![\d:]|\s*[a-zà-ú~]))*"
_CORRIDA = re.compile(
    rf"(?P<livro>{_LIVRO_TXT})\s(?P<spec>{_SPEC_TXT})(?:;\s(?:{_LIVRO_TXT}\s)?{_SPEC_TXT})*"
)
# Capítulo:versículo sem livro ("citada em 3:8", "(1:1; 10:1)") → livro do guia.
_SO_SPEC = re.compile(rf"(?<![\w:–-])(?P<refs>{_SPEC_TXT}(?:;\s{_SPEC_TXT})*)")


def _dentro_de_parenteses(texto: str, pos: int) -> bool:
    antes = texto[:pos]
    return antes.count("(") > antes.count(")")


def linkar_texto(texto: str, livro_padrao: str | None = None) -> Markup:
    """Acha referências num texto corrido e as transforma em links.

    Para não confundir palavras com abreviações ("Os 12 apóstolos", "Is"),
    fora de parênteses só vale referência com capítulo:versículo.
    """
    # (início, fim, referência, livro inicial: None = a referência já diz o livro)
    trechos: list[tuple[int, int, str, str | None]] = []
    for m in _CORRIDA.finditer(texto):
        if not codigo_livro(m["livro"]):
            continue
        if ":" not in m["spec"] and not _dentro_de_parenteses(texto, m.start()):
            continue
        trechos.append((m.start(), m.end(), m.group(), None))
    if livro_padrao:
        for m in _SO_SPEC.finditer(texto):
            if ":" in m["refs"] and not any(a <= m.start("refs") < b for a, b, *_ in trechos):
                trechos.append((m.start("refs"), m.end("refs"), m["refs"], livro_padrao))
    if not trechos:
        return escape(texto)

    partes, fim = [], 0
    for ini, fim_ref, ref, livro in sorted(trechos):
        partes.append(escape(texto[fim:ini]))
        partes.append(_linkar_com_livro(ref, livro))
        fim = fim_ref
    partes.append(escape(texto[fim:]))
    return Markup("").join(partes)


def _linkar_com_livro(ref: str, livro: str | None) -> Markup:
    """Como linkar(), mas começando com um livro já conhecido (refs sem livro)."""
    if livro is None:
        return Markup('<span class="ref-txt">{}</span>').format(linkar(ref))
    pedacos = []
    for trecho in ref.split(";"):
        texto = trecho.strip()
        url, _ = _link(texto, livro)
        pedacos.append(
            Markup('<a href="{}" target="_blank" rel="noopener">{}</a>').format(url, texto) if url else escape(texto)
        )
    return Markup('<span class="ref-txt">{}</span>').format(Markup("; ").join(pedacos))


@pass_context
def filtro_texto(ctx, texto: str) -> Markup:
    """Filtro Jinja `texto`: refs sem livro usam o livro da página (se houver)."""
    livro = ctx.get("livro")
    return linkar_texto(texto, livro.get("codigo") if livro else None)
