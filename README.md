# 🌱 obsidian-site

> Turn your [Obsidian](https://obsidian.md) vault into a beautiful, fast static website — with backlinks, full-text search, knowledge graph, and dark mode. **One command.**

<p align="center">
  <img src="https://img.shields.io/badge/python-3.8+-blue.svg" alt="Python 3.8+">
  <img src="https://img.shields.io/badge/license-MIT-green.svg" alt="MIT License">
  <img src="https://img.shields.io/badge/status-stable-brightgreen.svg" alt="Stable">
</p>

## ✨ Features

- 🔗 **Bidirectional links** — `[[wiki-links]]` become real links; backlinks auto-generated
- 🧠 **Interactive knowledge graph** — D3.js force-directed graph on the homepage
- 🔍 **Full-text search** — client-side search, press `/` to focus
- 🌓 **Dark mode** — auto-detects system preference, toggle with `Ctrl+T`
- 📱 **Responsive** — looks great on mobile and desktop
- ⚡ **Zero-config deploy** — GitHub Action to Cloudflare Pages (or GH Pages) included
- 🏷️ **Tag support** — frontmatter tags rendered on cards and searchable

## 🚀 Quick Start

```bash
# Install
pip install obsidian-site

# Build
obsidian-site ~/my-obsidian-vault --output ./public --name "My Digital Garden"

# Preview
cd public && python -m http.server 8080
# Open http://localhost:8080
```

## 📦 Usage

```
obsidian-site VAULT_PATH [options]

Arguments:
  VAULT_PATH          Path to your Obsidian vault

Options:
  -o, --output DIR    Output directory (default: ./site)
  -n, --name NAME     Site title (default: "My Digital Garden")
  -i, --ignore DIR    Additional directories to ignore
  -v, --version       Show version
```

### Example

```bash
obsidian-site ~/Notes \
  --output ./dist \
  --name "Alice's Digital Garden" \
  --ignore drafts attachments
```

## 🌐 Deploy

### Option A: Cloudflare Pages (recommended — free, fast)

1. Fork your vault repo
2. Add these secrets to your repo:
   - `CLOUDFLARE_API_TOKEN`
   - `CLOUDFLARE_ACCOUNT_ID`
3. Push — the included GitHub Action deploys automatically

### Option B: GitHub Pages

Edit `.github/workflows/deploy.yml` — uncomment the `peaceiris/actions-gh-pages` step and comment out Cloudflare.

### Option C: Any static host

The `public/` directory is pure HTML/CSS/JS. Drop it on Netlify, Vercel, S3, or any web server.

## 🏗️ How It Works

```
Your Obsidian Vault          obsidian-site                 Static Site
┌──────────────┐            ┌──────────────┐            ┌──────────────┐
│ note-a.md    │──parse──▶  │ Note objects  │──render──▶ │ note-a.html  │
│   [[note-b]] │            │  - slug       │            │   <link to b>│
│              │            │  - html       │            │              │
│ note-b.md    │──backlinks▶│  - links[]    │──graph───▶ │ index.html   │
│              │            │  - backlinks[]│            │   <D3 graph> │
└──────────────┘            └──────────────┘            └──────────────┘
```

1. **Parse** — walks your vault, extracts frontmatter (YAML), converts `[[wikilinks]]`
2. **Build graph** — resolves links and computes backlinks
3. **Render** — Jinja2 templates + Markdown → static HTML
4. **Index** — generates `search-index.json` for client-side search

## 🎨 Customization

Override templates by creating a `templates/` directory in your vault root:

```
my-vault/
├── templates/
│   ├── base.html      # Custom layout
│   ├── note.html      # Single note template
│   └── index.html     # Homepage template
├── note-1.md
└── note-2.md
```

The generator will use your templates instead of the built-in ones.

## 🔧 Development

```bash
git clone https://github.com/yourname/obsidian-site
cd obsidian-site
pip install -e ".[dev]"
```

## 📄 License

MIT — build your garden, share freely.

---

⭐ **Star this repo** if you want to see more features like RSS, Mermaid diagrams, and Obsidian Publish parity!
