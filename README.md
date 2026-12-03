# markor_webs

Notas en Markdown (Markor) → web estática para GitHub Pages.

```bash
./build.py
```

- Lee los `*.md` de esta carpeta y escribe `docs/` (una página por fichero + `index.html`).
- Cada `# Título` es un desplegable; la primera sección sale abierta.
- Las URLs sueltas se vuelven enlaces; las de YouTube y Bandcamp llevan además su reproductor.
- Los ids de Bandcamp los resuelve `~/Scripts/Musica/bandcamp/bandcamp_ids.py` (caché en `~/.cache/bandcamp_ids.json`).
- GitHub Pages: Settings → Pages → rama `main`, carpeta `/docs`.

Dependencias: `python-markdown`, `requests`.
