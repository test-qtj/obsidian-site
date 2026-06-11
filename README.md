# 🌱 obsidian-site

> Turn your [Obsidian](https://obsidian.md) vault into a beautiful, fast static website — with **backlinks, full-text search, interactive knowledge graph, and dark mode.** One command.

<p align="center">
  <img src="https://img.shields.io/badge/python-3.8+-blue.svg" alt="Python 3.8+">
  <img src="https://img.shields.io/badge/license-MIT-green.svg" alt="MIT License">
  <img src="https://img.shields.io/badge/status-stable-brightgreen.svg" alt="Stable">
  <img src="https://img.shields.io/pypi/v/obsidian-site?label=pypi" alt="PyPI">
</p>

## ✨ Features

- 🔗 **Bidirectional links** — `[[wiki-links]]` become real clickable links; backlinks are automatically computed
- 🧠 **Interactive knowledge graph** — D3.js force-directed graph on the homepage, showing how your notes connect
- 🔍 **Full-text search** — client-side search across all notes, press `/` to focus
- 🌓 **Dark mode** — auto-detects your system preference, toggle with `Ctrl+T`
- 📱 **Responsive** — works beautifully on mobile, tablet, and desktop
- ⚡ **Zero-config deploy** — GitHub Action included for Cloudflare Pages (or GitHub Pages)
- 🏷️ **Tag support** — YAML frontmatter tags rendered on cards and fully searchable
- 📄 **404 page** — dangling `[[wikilinks]]`? Get a friendly 404 suggesting related notes

## 🚀 Quick Start

```bash
# Install
pip install obsidian-site

# Build your garden
obsidian-site ~/my-obsidian-vault --output ./public --name "My Digital Garden"

# Preview locally
cd public && python -m http.server 8080
# → http://localhost:8080
```

## 📦 Usage

```
obsidian-site VAULT_PATH [options]

Arguments:
  VAULT_PATH          Path to your Obsidian vault directory

Options:
  -o, --output DIR    Output directory for the static site (default: ./site)
  -n, --name NAME     Site title shown in the nav bar (default: "My Digital Garden")
  -i, --ignore DIR    Additional directories to ignore (e.g. drafts, attachments)
  -v, --version       Print version number
```

### Example

```bash
obsidian-site ~/Notes \
  --output ./dist \
  --name "Alice's Digital Garden" \
  --ignore drafts attachments
```

## 🌐 Deploy

### Option A: Cloudflare Pages (recommended — free, fast, global CDN)

1. Fork this repo or push your vault to GitHub
2. Set these secrets in your repo:
   - `CLOUDFLARE_API_TOKEN`
   - `CLOUDFLARE_ACCOUNT_ID`
3. Push to `main` — the included GitHub Action deploys automatically

### Option B: GitHub Pages

Edit `.github/workflows/deploy.yml` — comment out the Cloudflare step and uncomment the `peaceiris/actions-gh-pages` step.

### Option C: Any static host

The `public/` directory is pure HTML/CSS/JS. Drop it on **Netlify, Vercel, S3, or any web server.**

## 🏗️ How It Works

```
Your Obsidian Vault          obsidian-site                 Static Site
┌──────────────┐            ┌──────────────┐            ┌──────────────┐
│ note-a.md    │──parse──▶  │ Note objects  │──render──▶ │ note-a.html  │
│   [[note-b]] │            │  - slug       │            │   <link to b>│
│              │            │  - html       │            │              │
│ note-b.md    │──backlinks▶│ - links[]     │──graph───▶ │ index.html   │
│              │            │ - backlinks[] │            │   <D3 graph> │
└──────────────┘            └──────────────┘            └──────────────┘
```

1. **Parse** — walks your entire vault, extracts YAML frontmatter, converts `[[wikilinks]]` to standard markdown links
2. **Build graph** — resolves all links and computes backlinks bidirectionally
3. **Render** — Jinja2 templates + Python Markdown → clean static HTML
4. **Index** — generates `search-index.json` for instant client-side search

## 🎨 Customization

Place a `templates/` folder in your vault root to override the built-in templates:

```
my-vault/
├── templates/
│   ├── base.html      # Custom layout wrapper
│   ├── note.html      # Single-note page template
│   └── index.html     # Homepage template
├── note-1.md
└── note-2.md
```

All Jinja2 variables from the built-in templates are available.

## 🔧 Development

```bash
git clone https://github.com/test-qtj/obsidian-site
cd obsidian-site
pip install -e .
```

## 🤝 Contributing

Pull requests are welcome! Ideas for contributions:
- RSS/Atom feed generation
- Mermaid diagram rendering
- Obsidian Publish feature parity
- Plugin system for custom processors

## 📄 License

MIT © 2024 — build your garden, share freely.

---

⭐ **Star this repo** if you want a simple way to publish your Obsidian notes!
