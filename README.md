# morefish-index

A minimal, config-driven static landing page for [morefish.tech](https://morefish.tech).

- **Zero dependencies** — pre-rendered to a single static `index.html` using Python 3
- **SEO-ready** — semantic HTML, Open Graph, Twitter Card, and JSON-LD
- **Light / Dark mode** — follows system preference with a manual toggle
- **Playful touch** — tiny interactive ASCII fish tank

## Usage

1. Edit `config.json` to update site info or project links (`hidden: true` items are excluded from the build).
2. Build the static page:

```bash
python3 build.py
```

3. Open `index.html` to preview, then deploy it to any static host (or configure `.env.local` and run `./publish.sh`).

## Structure

- `config.json` — site metadata and project list
- `template.html` — HTML/CSS/JS template
- `build.py` — config validator and static builder
- `index.html` — generated static output
