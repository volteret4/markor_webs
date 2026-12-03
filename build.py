#!/usr/bin/env python3
"""
Markdown (Markor) → HTML estático para GitHub Pages.

- Cada .md del directorio fuente es una página; docs/index.html las lista.
- Cada «# Título» es una sección desplegable (<details>); la primera sale abierta.
- Las URLs sueltas se convierten en enlaces.
- Los enlaces a YouTube y Bandcamp llevan además su reproductor embebido
  (los ids de Bandcamp salen de ~/Scripts/Musica/bandcamp/bandcamp_ids.py).

Uso: build.py [carpeta_md] [carpeta_salida]     (por defecto: . y ./docs)
"""
import html
import re
import sys
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import markdown

sys.path.insert(0, str(Path.home() / "Scripts/Musica/bandcamp"))
import bandcamp_ids  # noqa: E402

AQUI = Path(__file__).resolve().parent
URL_SUELTA = re.compile(r"(?<![(<\[\"'=])\bhttps?://[^\s<>()\[\]]+[^\s<>()\[\].,;:!?\"'`]")
ENLACE_HTML = re.compile(r'<a href="([^"]+)">(.*?)</a>', re.S)
SECCION = re.compile(r"^# (.+)$", re.M)
BLOQUE_CODIGO = re.compile(r"^(```|~~~).*?^\1", re.M | re.S)


# ── Embeds ───────────────────────────────────────────────────────────────────

def _segundos(t):
    """'1h2m3s', '90', '90s' → 3723 / 90."""
    if not t:
        return 0
    if t.isdigit():
        return int(t)
    m = re.fullmatch(r"(?:(\d+)h)?(?:(\d+)m)?(?:(\d+)s)?", t)
    return sum(int(x or 0) * f for x, f in zip(m.groups(), (3600, 60, 1))) if m else 0


def youtube_embed(url):
    u = urlparse(html.unescape(url))
    host = u.netloc.lower().removeprefix("www.").removeprefix("m.").removeprefix("music.")
    q = parse_qs(u.query)
    vid = None
    if host == "youtu.be":
        vid = u.path.strip("/").split("/")[0]
    elif host == "youtube.com":
        if u.path == "/watch":
            vid = q.get("v", [None])[0]
        elif u.path == "/playlist" and "list" in q:
            return f"https://www.youtube-nocookie.com/embed/videoseries?list={q['list'][0]}"
        else:
            m = re.match(r"/(?:shorts|live|embed)/([\w-]{11})", u.path)
            vid = m.group(1) if m else None
    if not vid or not re.fullmatch(r"[\w-]{11}", vid):
        return None
    params = []
    if "list" in q:
        params.append(f"list={q['list'][0]}")
    inicio = _segundos((q.get("t") or q.get("start") or [""])[0])
    if inicio:
        params.append(f"start={inicio}")
    return f"https://www.youtube-nocookie.com/embed/{vid}" + ("?" + "&".join(params) if params else "")


def embed_html(url):
    src = youtube_embed(url)
    if src:
        return (f'<span class="embed yt"><iframe src="{html.escape(src)}" loading="lazy" '
                f'referrerpolicy="strict-origin-when-cross-origin" allowfullscreen '
                f'allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share">'
                f'</iframe></span>')
    if bandcamp_ids.es_bandcamp(html.unescape(url)):
        info = bandcamp_ids.resolver(html.unescape(url))
        if info:
            src = bandcamp_ids.embed_url(info["tipo"], info["id"], bgcol="1e1e2e", linkcol="cba6f7")
            return (f'<span class="embed bc"><iframe src="{html.escape(src)}" loading="lazy" seamless>'
                    f'</iframe></span>')
        print(f"  ⚠ sin id de Bandcamp: {url}", file=sys.stderr)
    return None


# ── Markdown ─────────────────────────────────────────────────────────────────

def autoenlazar(texto):
    """URLs sueltas → <url> (fuera de bloques de código)."""
    trozos, pos = [], 0
    for m in BLOQUE_CODIGO.finditer(texto):
        trozos.append(URL_SUELTA.sub(r"<\g<0>>", texto[pos:m.start()]))
        trozos.append(m.group(0))
        pos = m.end()
    trozos.append(URL_SUELTA.sub(r"<\g<0>>", texto[pos:]))
    return "".join(trozos)


def md_a_html(texto):
    cuerpo = markdown.markdown(autoenlazar(texto), extensions=["extra", "sane_lists", "nl2br"])

    def con_embed(m):
        href = m.group(1)
        emb = embed_html(href)
        enlace = f'<a href="{href}" target="_blank" rel="noopener">{m.group(2)}</a>'
        return enlace + (emb or "")

    return ENLACE_HTML.sub(con_embed, cuerpo)


def slug(texto):
    s = re.sub(r"[^\w]+", "-", texto.lower()).strip("-")
    return s or "seccion"


def secciones(texto):
    """(intro, [(titulo, cuerpo), …]) partiendo por «# » fuera de bloques de código."""
    codigo = [(m.start(), m.end()) for m in BLOQUE_CODIGO.finditer(texto)]
    cortes = [m for m in SECCION.finditer(texto) if not any(a <= m.start() < b for a, b in codigo)]
    if not cortes:
        return texto, []
    intro = texto[:cortes[0].start()]
    partes = []
    for i, m in enumerate(cortes):
        fin = cortes[i + 1].start() if i + 1 < len(cortes) else len(texto)
        partes.append((m.group(1).strip(), texto[m.end():fin]))
    return intro, partes


# ── Páginas ──────────────────────────────────────────────────────────────────

def plantilla(titulo, cuerpo, volver=True):
    nav = '<nav><a href="index.html">← índice</a></nav>' if volver else ""
    return f"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(titulo)}</title>
<link rel="stylesheet" href="style.css">
</head>
<body>
{nav}
<header><h1>{html.escape(titulo)}</h1>
<div class="botones"><button onclick="todo(true)">abrir todo</button><button onclick="todo(false)">cerrar todo</button></div>
</header>
<main>
{cuerpo}
</main>
<script>
function todo(abrir) {{ document.querySelectorAll('details').forEach(d => d.open = abrir); }}
if (location.hash) {{ const d = document.getElementById(location.hash.slice(1)); if (d && d.tagName === 'DETAILS') d.open = true; }}
</script>
</body>
</html>
"""


def titulo_pagina(md):
    return md.stem.replace("_", " ").replace("-", " ")


def construir_pagina(md, salida):
    intro, partes = secciones(md.read_text(encoding="utf-8"))
    bloques = []
    if intro.strip():
        bloques.append(f'<div class="intro">{md_a_html(intro)}</div>')
    vistos = {}
    for i, (titulo, cuerpo) in enumerate(partes):
        s = slug(titulo)
        vistos[s] = vistos.get(s, 0) + 1
        if vistos[s] > 1:
            s = f"{s}-{vistos[s]}"
        titulo_html = markdown.markdown(titulo).removeprefix("<p>").removesuffix("</p>")
        bloques.append(
            f'<details id="{s}"{" open" if i == 0 else ""}>\n'
            f'<summary><h2>{titulo_html}</h2><a class="ancla" href="#{s}">#</a></summary>\n'
            f'<div class="contenido">{md_a_html(cuerpo)}</div>\n</details>')
    destino = salida / f"{md.stem}.html"
    destino.write_text(plantilla(titulo_pagina(md), "\n".join(bloques)), encoding="utf-8")
    return destino


def main():
    origen = Path(sys.argv[1]) if len(sys.argv) > 1 else AQUI
    salida = Path(sys.argv[2]) if len(sys.argv) > 2 else AQUI / "docs"
    salida.mkdir(parents=True, exist_ok=True)
    mds = sorted(p for p in origen.glob("*.md") if p.name.lower() != "readme.md")
    paginas = []
    for md in mds:
        print(f"→ {md.name}")
        paginas.append((titulo_pagina(md), construir_pagina(md, salida).name))
    lista = "\n".join(f'<li><a href="{html.escape(f)}">{html.escape(t)}</a></li>' for t, f in paginas)
    (salida / "index.html").write_text(
        plantilla("markor webs", f'<ul class="indice">\n{lista}\n</ul>', volver=False)
        .replace('<div class="botones">', '<div class="botones" hidden>'), encoding="utf-8")
    css = AQUI / "style.css"
    (salida / "style.css").write_text(css.read_text(encoding="utf-8"), encoding="utf-8")
    (salida / ".nojekyll").touch()
    print(f"✓ {len(paginas)} páginas en {salida}")


if __name__ == "__main__":
    main()
