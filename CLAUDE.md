# CLAUDE.md — Panorama Bíblico

Site estático pessoal de panorama e estudos bíblicos: uma **biblioteca** (`index.html`) que lista os 66 livros e um **guia de estudo por livro**, todos com o mesmo padrão visual e editorial, para revisão rápida.

O conteúdo fica em **YAML**; o HTML é **gerado** por templates Jinja2 com `uv run build` em `dist/`. O site final é HTML + CSS e **funciona por completo sem JS**; JavaScript só entra como extra opcional (hoje, apenas o seletor de tema).

Idioma de todo o conteúdo, código comentado e respostas: **português do Brasil**.

---

## Estrutura de pastas

```
/
├── conteudo/
│   ├── biblioteca.yaml   # Catálogo: os 66 livros (testamento, categoria, nome, slug)
│   ├── cronologia.yaml   # Períodos da linha do tempo geral (linha-do-tempo.html)
│   └── livros/
│       ├── atos-apostolos.yaml
│       ├── romanos.yaml
│       └── <slug>.yaml   # Conteúdo de um guia (existir = livro disponível)
├── templates/
│   ├── base.html         # <head> comum (fontes, CSS)
│   ├── index.html        # Biblioteca (estilos próprios em <style>)
│   ├── linha-do-tempo.html  # Linha do tempo geral (de cronologia.yaml)
│   ├── personagens.html  # Índice de personagens (gerado das seções `pessoas` dos guias)
│   ├── 404.html          # Página não encontrada (links absolutos /biblia-estudo/)
│   ├── livro.html        # Página de um guia: hero, nav, seções, footer
│   └── componentes.html  # Macros: hero, panorama, esboco, viagens, pessoas, tema, chips
├── assets/
│   ├── style.css         # Folha de estilo única (temas, impressão), copiada para dist/assets/
│   ├── tema.js           # Seletor de tema (único JS; opcional)
│   ├── favicon.svg
│   └── fonts/            # Fraunces e Source Sans 3 em woff2 (OFL), sem Google Fonts
├── src/panorama/         # Ferramentas Python, rodadas com uv
│   ├── build.py          # `uv run build` — valida os YAMLs e gera dist/
│   ├── referencias.py    # Referências → links ref.ly (ARA no Logos/biblia.com)
│   ├── server.py         # `uv run serve` — gera, serve dist/ e regera ao salvar
│   └── check.py          # `uv run check` — gera e verifica links, âncoras, esqueleto
├── dist/                 # GERADO (não editar, não versionar): index.html, livros/, assets/
├── legado/               # HTMLs escritos à mão antes da migração (referência; pode ser apagado)
├── pyproject.toml        # Projeto uv (dependências: jinja2, pyyaml)
└── .python-version       # Python 3.13 (gerenciado pelo uv)
```

- **Nunca editar `dist/`**: tudo ali é sobrescrito a cada build. Edite `conteudo/`, `templates/` ou `assets/`.
- Em `dist/`, as páginas de `livros/` referenciam `../assets/style.css` e voltam com `../index.html`.
- Textos do YAML são escapados (autoescape): escreva texto puro, sem HTML.

## Nome dos arquivos (slug)

- Minúsculas, sem acentos, palavras separadas por hífen: `atos-apostolos`, `1-corintios`, `cantares-de-salomao`.
- Números de livros vêm como algarismo: `1-samuel`, `2-timoteo`, `3-joao`.
- O slug de cada livro já está definido em `conteudo/biblioteca.yaml`; o arquivo do guia deve ter exatamente esse nome (`conteudo/livros/<slug>.yaml`).

---

## Adicionar um livro novo (checklist)

1. Criar `conteudo/livros/<slug>.yaml` copiando um guia existente do **mesmo gênero** (narrativa → `atos-apostolos.yaml`; carta → `romanos.yaml`; evangelho → `marcos.yaml`).
2. Pronto: o livro passa a aparecer como disponível na biblioteca e o contador `X / 66` é atualizado automaticamente.
3. Se precisar de um componente visual novo: CSS em `assets/style.css`, macro em `templates/componentes.html`, novo `tipo` de seção em `build.py` (validação + `LARGURAS`).
4. Rodar `uv run check` (valida o YAML, gera o site e confere links, âncoras e esqueleto) e conferir no navegador (`uv run serve`) as referências bíblicas.

Não renomear nem reordenar os livros de `biblioteca.yaml`: a ordem e as categorias seguem o cânon protestante (39 AT + 27 NT). O `nome` no YAML do guia deve ser igual ao do catálogo.

---

## Formato do YAML de um guia

```yaml
nome: Tito                          # igual ao catálogo; vira <h1> e "<nome> — Guia de Estudo"
kicker: Material de apoio ao estudo · Carta pastoral
lede: Uma ou duas frases que capturam o livro inteiro.
stats:                              # exatamente 4
  - {n: '3', l: capítulos}
panorama:                           # Parte 1 (título, tag e nav são fixos no template)
  cards:                            # exatamente 6
    - {titulo: Autor, texto: ...}
  tese: {texto: Versículo-chave parafraseado., ref: Tito 2:11-12}
  divisoes:                         # exatamente 3 → p1, p2, p3
    - {cap: Cap. 1, titulo: Líderes, texto: ...}
secoes:                             # em ordem; cada uma vira <section id> + link no nav
  - id: estrutura
    nav: Estrutura                  # opcional (padrão: o titulo)
    tag: Parte 2
    titulo: Estrutura da carta
    intro: Parágrafo opcional abaixo do título.
    tipo: esboco                    # esboco | viagens | pessoas
    blocos:                         # bloco N → cor pN (fase: p1|p2|p3 para forçar)
      - cap: Bloco 1 · Cap. 1
        titulo: Organizar a igreja
        itens:
          - {titulo: ..., texto: ..., ref: Tito 1:5-9}
  - id: viagens
    tag: Parte 3
    titulo: As viagens de Paulo
    tipo: viagens                   # até 4 (j1..j4)
    viagens:
      - titulo: Primeira viagem missionária
        ref: Atos 13:1 – 14:28
        rota: [Antioquia, Chipre, Perge]
        paradas:
          - {local: Chipre, texto: ..., ref: At 13:4-12}   # local é opcional
  - id: pessoas
    tag: Anexo
    titulo: Pessoas e grupos
    tipo: pessoas
    pessoas:
      - {nome: Tito, papel: mission, funcao: Colaborador em Creta, texto: ..., ref: Tt 1:4-5}
rodape: ...                         # opcional; sem ele, usa o rodapé padrão
revisado: true                      # opcional; sem ele, o guia aparece como "Rascunho"
perguntas:                          # opcional; somadas às perguntas automáticas da seção Revisão
  - {p: Por que Paulo deixou Tito em Creta?, r: Para organizar as igrejas., ref: Tt 1:5}
```

Todo guia termina com a seção **Revisão** (`#revisao`, gerada pelo `build`): perguntas em `<details>` tiradas dos cards do Panorama (Autor, Destinatário, Data, Ocasião, Gênero, Tema central), da tese e das divisões, mais as do campo `perguntas`. Depois do `<main>` vem a navegação anterior/próximo na ordem do cânon, com a categoria. Só marque `revisado: true` depois de conferir o guia com a Bíblia.

O `build` valida o YAML e aponta arquivo e campo de cada erro. Larguras são automáticas: Panorama e `esboco` usam `.wrap`; `viagens` e `pessoas` usam `.wrap-wide`.

## Esqueleto de um guia de livro (HTML gerado)

Toda página de livro gerada segue esta ordem:

```html
<!DOCTYPE html>
<html lang="pt-BR">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{Livro} — Guia de Estudo</title>
  <!-- description, canonical, Open Graph, favicon, preload das fontes locais, tema.js -->
  <link rel="stylesheet" href="../assets/style.css">
</head>
<body>
  <header class="hero">        <!-- kicker, h1, lede, stat-row com 4 stats -->
  <nav class="section-nav">    <!-- "← Biblioteca" + links para cada seção -->
  <main>
    <section id="panorama">    <!-- Parte 1 — sempre presente -->
    <section id="...">         <!-- Parte 2 — esboço adaptado ao gênero -->
    <section id="...">         <!-- Parte 3 / Anexo — conforme o livro -->
  </main>
  <footer>                     <!-- "material de apoio ao estudo" + "consulte sua Bíblia" -->
</body>
</html>
```

### Hero
- `.kicker`: `Material de apoio ao estudo` (+ ` · Carta`, ` · Profeta`, etc., quando ajudar).
- `h1`: nome do livro.
- `.lede`: 1–2 frases que capturam o livro inteiro.
- `.stat-row` com **4** `.stat`: nº de capítulos, data/período, gênero ou dado marcante, autor.

### Parte 1 — Panorama geral (`#panorama`, container `.wrap`)
- `.card-grid` com **6** `.info-card`: Autor, Destinatário, Data (e local), Ocasião ou Gênero, Tema central, + um card específico do livro (ex.: Protagonistas).
- `.thesis`: versículo-chave **parafraseado** + `.ref` com a referência.
- `.structure-row` com 3 `.seg` (`p1`, `p2`, `p3`): as grandes divisões do livro, com capítulos em `.cap`.

### Parte 2 — Esboço (adaptar ao gênero)
| Gênero | Título da seção | Exemplo |
|---|---|---|
| Narrativa / histórico | "Linha do tempo e esboço explicativo" (`#linha-do-tempo`) | Atos |
| Carta / epístola | "Estrutura do argumento" (`#estrutura`) | Romanos |
| Profético | Oráculos / blocos proféticos | — |
| Poético / sapiencial | Temas ou estrutura literária | — |

Usa `.timeline` → `.tl-phase` (com `.cap` "Bloco N · Capítulos X–Y") → `.tl-item p1|p2|p3` com `h4`, `p` e `.ref`. As classes `p1/p2/p3` devem casar com os segmentos da `.structure-row`.

### Parte 3 / Anexos (opcional, conforme o livro)
- **Viagens / rotas** (`.journey-card j1..j4` com `.route` e `.stop-list`) — quando houver deslocamentos relevantes.
- **Personagens** (`#personagens`, livros narrativos) ou **Pessoas mencionadas** (`#pessoas`, cartas): `.char-grid` de `.char-card` com `h4`, `.role`, `p`, `.ref`.
  - Classes de papel: `role-jerusalem` (liderança / figura central), `role-mission` (missão / protagonistas em movimento), `role-supporting` (coadjuvantes), `role-antagonist` (opositores). `highlight` para destacar um caso curioso.
  - Seções de anexo usam container `.wrap-wide`; Panorama e esboço usam `.wrap`.
- Cada `.section-head` tem `.tag` ("Parte 1", "Parte 2", "Anexo") + `h2`.

### Footer
Texto padrão (em `build.py`, `RODAPE_PADRAO`): material de apoio ao estudo; os eventos e argumentos foram resumidos com as próprias palavras do guia — para o texto exato, consultar a Bíblia na referência indicada. Use `rodape` no YAML só para um texto próprio do livro.

---

## Regras editoriais

- **Não transcrever o texto bíblico.** Todo conteúdo é resumo/paráfrase com palavras próprias, sempre acompanhado da referência.
- Toda referência (`ref`) vira link para o texto na ARA (`ref.ly/<Livro><cap>.<vers>;bb-sbb-ra`, abre no Logos ou no biblia.com, sem login). Cada trecho separado por `;` ou `,` é um link; um trecho sem livro herda o anterior. Livros e abreviações aceitos estão em `src/panorama/referencias.py`; o `check` avisa sobre referência que não virou link. Referências no meio do texto (`(At 15:13; Gl 1:19)`, `citada em 3:8`) também viram links: fora de parênteses só com `cap:vers`; sem livro, usa o livro do guia.
- Formato de referência:
  - Em `.ref` de timeline e thesis: nome por extenso — `Romanos 3:21-31`, `Atos 2:42-47; 3; 4:1-22`.
  - Em cards de personagens e listas de paradas: abreviado — `Rm 16:1-2`, `At 13:4-12`.
  - Intervalos entre capítulos com travessão (–): `Romanos 2:1–3:8`, `Atos 15:36–28:31`.
- Tom: didático, claro, objetivo; frases curtas pensadas para revisão rápida. Evitar jargão sem explicação.
- Em questões debatidas (autoria, datação, interpretação), apresentar a posição tradicional e mencionar quando há divergência entre estudiosos, sem polemizar.
- Datas aproximadas com `~` ou "por volta de"; "d.C." / "a.C.".

---

## Design system (em `assets/style.css`)

Paleta (variáveis CSS — usar sempre as variáveis, nunca hex soltos nas páginas):

| Variável | Uso |
|---|---|
| `--papyrus`, `--papyrus-deep` | fundo da página / hover |
| `--paper-card` | fundo dos cards |
| `--ink`, `--ink-soft` | texto principal / secundário |
| `--sea`, `--sea-deep` | cor primária (bordas, links) |
| `--clay`, `--clay-deep` | acento (referências, hover, foco) |
| `--gold` | terceiro acento |
| `--line` | bordas e divisores |

- Tipografia: **Fraunces** (títulos, `h1–h4`, números) e **Source Sans 3** (texto), hospedadas em `assets/fonts/`.
- Temas: **Papiro** (padrão), **Claro** e **Noite**, redefinindo as variáveis em `:root[data-tema=…]`. Sem escolha salva, segue o sistema (claro → Papiro, escuro → Noite). Toda cor nova precisa ser variável e funcionar nos três temas — inclusive em `@media print`, que força tons claros.
- Hero e cabeçalhos de viagem usam `--hero-from/--hero-to`, `--on-dark*` e `--j1..--j4` (texto claro sobre fundo escuro em todos os temas).
- Largura: `.wrap` = 760px (leitura), `.wrap-wide` = 960px (grades).
- Acessibilidade: manter `:focus-visible`, `prefers-reduced-motion`, contraste e `lang="pt-BR"`.
- Responsivo: breakpoint em 600px; grades com `auto-fit/auto-fill` + `minmax`.
- Estilos específicos de uma única página podem ficar em `<style>` no template dela (como em `templates/index.html`); qualquer coisa reutilizável vai para `style.css`. Nada de `style=""` inline no conteúdo.

---

## O que não fazer

- Não adicionar frameworks, bundlers, CDNs ou dependências sem pedir.
- JavaScript só como extra: o conteúdo e a navegação funcionam sem ele; scripts pequenos, em `assets/`, sem bibliotecas nem serviços externos; dados só no navegador (localStorage).
- Não mudar a paleta, as fontes ou a estrutura das seções de forma global sem pedir — a consistência entre livros é o ponto do projeto.
- Não quebrar os guias existentes ao alterar `style.css` ou os templates: conferir Atos (viagens) e Romanos (intro de seção) depois de qualquer mudança, e rodar `uv run check`.
- Não editar `dist/` à mão. Não sobrescrever edições manuais nos YAMLs; fazer alterações pontuais.

## Testar localmente

```bash
uv run serve            # http://localhost:8000 — regera ao salvar (--port N, --open, --host 0.0.0.0 p/ celular)
uv run build            # só gera dist/
uv run check            # valida, gera e verifica links, âncoras, contador e esqueleto
```

## Publicação

Cada push em `main` roda `.github/workflows/pages.yml`: `uv run --locked check` e, se passar, publica `dist/` no GitHub Pages (https://jms5.github.io/biblia-estudo/). Se o check falhar, o site publicado continua na versão anterior. Os links são relativos, então o site funciona no subcaminho `/biblia-estudo/`.
