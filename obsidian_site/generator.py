"""Generate a static HTML site from parsed Obsidian notes."""

import json
import shutil
from pathlib import Path

import markdown
from jinja2 import Environment, PackageLoader, select_autoescape

from .parser import Note, convert_wiki_links_to_md_links

TEMPLATE_DIR = Path(__file__).parent / "templates"
STATIC_DIR = Path(__file__).parent / "static"


class Generator:
    def __init__(self, notes: dict[str, Note], vault_name: str = "My Garden"):
        self.notes = notes
        self.vault_name = vault_name
        self.md = markdown.Markdown(extensions=[
            "markdown.extensions.fenced_code",
            "markdown.extensions.tables",
            "markdown.extensions.toc",
            "markdown.extensions.codehilite",
            "markdown.extensions.footnotes",
            "markdown.extensions.nl2br",
            "markdown.extensions.sane_lists",
        ])
        self.jinja = Environment(
            loader=PackageLoader("obsidian_site", "templates"),
            autoescape=select_autoescape(["html"]),
        )
        self.search_index: list[dict] = []

    def render_note(self, note: Note) -> str:
        """Render a single note to HTML."""
        # Convert [[wikilinks]] to markdown links
        md_text = convert_wiki_links_to_md_links(note.content)
        note.html = self.md.convert(md_text)

        # Collect linked notes for context
        linked_notes = [self.notes[s] for s in note.links if s in self.notes]
        backlinked_notes = [self.notes[s] for s in note.backlinks if s in self.notes]

        # Build search entry
        self.search_index.append({
            "slug": note.slug,
            "title": note.title,
            "content": note.content[:500],
            "tags": note.tags,
        })

        template = self.jinja.get_template("note.html")
        return template.render(
            note=note,
            linked_notes=linked_notes,
            backlinked_notes=backlinked_notes,
            all_notes=self.notes,
            vault_name=self.vault_name,
        )

    def render_index(self) -> str:
        """Render the home page with note list and graph."""
        template = self.jinja.get_template("index.html")
        return template.render(
            notes=sorted(self.notes.values(), key=lambda n: n.title.lower()),
            vault_name=self.vault_name,
        )

    def render_graph_data(self) -> str:
        """Render the graph data as JSON (nodes + edges)."""
        nodes = []
        edges = []
        seen_slugs = set()

        for note in self.notes.values():
            if note.slug not in seen_slugs:
                # Size node by connection count
                degree = len(note.links) + len(note.backlinks)
                nodes.append({
                    "id": note.slug,
                    "name": note.title,
                    "url": note.url,
                    "degree": degree,
                    "tags": note.tags,
                })
                seen_slugs.add(note.slug)

            for target in note.links:
                if target in self.notes:
                    edges.append({
                        "source": note.slug,
                        "target": target,
                    })

        return json.dumps({"nodes": nodes, "edges": edges}, ensure_ascii=False)

    def build(self, output_dir: str | Path) -> None:
        """Build the full static site."""
        out = Path(output_dir)
        out.mkdir(parents=True, exist_ok=True)

        # --- Static assets ---
        if STATIC_DIR.exists():
            shutil.copytree(STATIC_DIR, out / "static", dirs_exist_ok=True)

        # Write inline static assets if no static/ dir
        js_path = out / "static" / "app.js"
        css_path = out / "static" / "style.css"
        js_path.parent.mkdir(parents=True, exist_ok=True)
        js_path.write_text(_APP_JS, encoding="utf-8")
        css_path.write_text(_STYLE_CSS, encoding="utf-8")

        # --- Note pages ---
        notes_dir = out
        notes_dir.mkdir(parents=True, exist_ok=True)
        for note in self.notes.values():
            html = self.render_note(note)
            (notes_dir / f"{note.slug}.html").write_text(html, encoding="utf-8")

        # --- Search index ---
        (out / "search-index.json").write_text(
            json.dumps(self.search_index, ensure_ascii=False), encoding="utf-8"
        )

        # --- Graph data ---
        (out / "static" / "graph-data.json").write_text(
            self.render_graph_data(), encoding="utf-8"
        )

        # --- Home page ---
        (out / "index.html").write_text(self.render_index(), encoding="utf-8")

        # --- 404 page ---
        template_404 = self.jinja.get_template("404.html")
        (out / "404.html").write_text(
            template_404.render(vault_name=self.vault_name, all_notes=self.notes),
            encoding="utf-8"
        )

        print(f"[+] Site built: {out}")
        print(f"    {len(self.notes)} notes")
        print(f"    {sum(len(n.links) for n in self.notes.values())} links")
        print(f"    Search index ready")
        print(f"\n    Open: file://{out.resolve()}/index.html")


# ── Inline static assets (self-contained, no CDN deps) ──

_APP_JS = r"""
// ── Dark mode toggle ──
(function() {
  const saved = localStorage.getItem('obsidian-site-theme');
  const prefersDark = window.matchMedia('(prefers-color-scheme: dark)').matches;
  if (saved === 'dark' || (!saved && prefersDark)) {
    document.documentElement.classList.add('dark');
  }
})();

function toggleTheme() {
  const isDark = document.documentElement.classList.toggle('dark');
  localStorage.setItem('obsidian-site-theme', isDark ? 'dark' : 'light');
}

// ── Full-text search ──
let searchIndex = [];
fetch('/search-index.json')
  .then(r => r.json())
  .then(data => { searchIndex = data; });

function doSearch(query) {
  const results = document.getElementById('search-results');
  const input = document.getElementById('search-input');
  if (!query) {
    results.innerHTML = '';
    results.classList.remove('active');
    return;
  }
  results.classList.add('active');
  const q = query.toLowerCase();
  const hits = searchIndex.filter(item =>
    item.title.toLowerCase().includes(q) ||
    item.content.toLowerCase().includes(q) ||
    item.tags.some(t => t.toLowerCase().includes(q))
  ).slice(0, 20);

  results.innerHTML = hits.length
    ? hits.map(h => `<a href="/${h.slug}.html" class="search-hit">
        <strong>${escapeHtml(h.title)}</strong>
        ${h.tags.length ? '<span class="tags">' + h.tags.map(t => '#' + t).join(' ') + '</span>' : ''}
      </a>`).join('')
    : '<div class="search-hit empty">No results</div>';
}

function escapeHtml(s) {
  const d = document.createElement('div');
  d.textContent = s;
  return d.innerHTML;
}

// ── Keyboard shortcuts ──
document.addEventListener('keydown', e => {
  if (e.key === '/' && !e.target.closest('input,textarea,[contenteditable]')) {
    e.preventDefault();
    document.getElementById('search-input')?.focus();
  }
  if (e.key === 't' && e.ctrlKey) {
    e.preventDefault();
    toggleTheme();
  }
});

// ── Back-to-top ──
window.addEventListener('scroll', () => {
  const btn = document.getElementById('back-to-top');
  if (btn) btn.style.display = window.scrollY > 500 ? 'block' : 'none';
});
function scrollToTop() { window.scrollTo({top: 0, behavior: 'smooth'}); }
"""

_STYLE_CSS = r"""
/* ── CSS Variables & Reset ── */
:root {
  --bg: #fefefe;
  --bg-alt: #f5f5f5;
  --bg-card: #ffffff;
  --text: #1a1a1a;
  --text-muted: #6b7280;
  --border: #e5e7eb;
  --accent: #6366f1;
  --accent-hover: #4f46e5;
  --link: #2563eb;
  --tag-bg: #ede9fe;
  --tag-text: #6d28d9;
  --code-bg: #f3f4f6;
  --shadow: 0 1px 3px rgba(0,0,0,.08);
  --radius: 8px;
  --max-width: 800px;
  --font: system-ui, -apple-system, 'Segoe UI', sans-serif;
  --mono: 'SF Mono', 'Fira Code', 'Cascadia Code', monospace;
}

.dark {
  --bg: #111827;
  --bg-alt: #1f2937;
  --bg-card: #1f2937;
  --text: #f3f4f6;
  --text-muted: #9ca3af;
  --border: #374151;
  --accent: #818cf8;
  --accent-hover: #6366f1;
  --link: #60a5fa;
  --tag-bg: #312e81;
  --tag-text: #c7d2fe;
  --code-bg: #1e293b;
  --shadow: 0 1px 3px rgba(0,0,0,.3);
}

*, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }

body {
  font-family: var(--font);
  background: var(--bg);
  color: var(--text);
  line-height: 1.7;
  transition: background .2s, color .2s;
}

/* ── Layout ── */
nav {
  position: sticky; top: 0; z-index: 100;
  background: var(--bg);
  border-bottom: 1px solid var(--border);
  padding: .5rem 1rem;
  display: flex; align-items: center; gap: .75rem;
  flex-wrap: wrap;
}

nav a.home { font-weight: 700; font-size: 1.1rem; color: var(--text); text-decoration: none; }
nav a.home:hover { color: var(--accent); }

.search-wrap { position: relative; flex: 1; max-width: 360px; }
.search-wrap input {
  width: 100%; padding: .4rem .75rem; border-radius: var(--radius);
  border: 1px solid var(--border); background: var(--bg-alt); color: var(--text);
  font-size: .9rem; outline: none;
}
.search-wrap input:focus { border-color: var(--accent); }

#search-results {
  display: none; position: absolute; top: 100%; left: 0; right: 0;
  background: var(--bg-card); border: 1px solid var(--border);
  border-radius: var(--radius); max-height: 300px; overflow-y: auto;
  margin-top: 4px; box-shadow: var(--shadow); z-index: 200;
}
#search-results.active { display: block; }
.search-hit { display: block; padding: .5rem .75rem; text-decoration: none; color: var(--text); border-bottom: 1px solid var(--border); }
.search-hit:hover { background: var(--bg-alt); }
.search-hit strong { display: block; }
.search-hit .tags { font-size: .8rem; color: var(--accent); }
.search-hit.empty { color: var(--text-muted); }

.btn {
  padding: .35rem .75rem; border: 1px solid var(--border); border-radius: var(--radius);
  background: var(--bg-card); color: var(--text); cursor: pointer;
  font-size: .85rem; transition: .15s;
}
.btn:hover { background: var(--bg-alt); border-color: var(--accent); }

main { max-width: var(--max-width); margin: 2rem auto; padding: 0 1.5rem; }

/* ── Home: note list ── */
.note-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(240px, 1fr)); gap: 1rem; margin-top: 1.5rem; }
.note-card {
  background: var(--bg-card); border: 1px solid var(--border);
  border-radius: var(--radius); padding: 1rem; box-shadow: var(--shadow);
  transition: .15s; text-decoration: none; color: inherit; display: block;
}
.note-card:hover { border-color: var(--accent); transform: translateY(-1px); }
.note-card h3 { font-size: 1rem; margin-bottom: .25rem; }
.note-card .meta { font-size: .8rem; color: var(--text-muted); }
.note-card .tags { margin-top: .5rem; }
.tag {
  display: inline-block; background: var(--tag-bg); color: var(--tag-text);
  padding: .1rem .5rem; border-radius: 999px; font-size: .75rem; margin-right: .3rem;
}

.graph-container { margin: 2rem 0; padding: 1rem; background: var(--bg-alt); border-radius: var(--radius); text-align: center; }
.graph-container svg { max-width: 100%; }

/* ── Note page ── */
.note-header { margin-bottom: 2rem; padding-bottom: 1rem; border-bottom: 1px solid var(--border); }
.note-header h1 { font-size: 2rem; margin-bottom: .5rem; }
.note-header .path { font-size: .85rem; color: var(--text-muted); font-family: var(--mono); }

.note-content { }
.note-content h1, .note-content h2, .note-content h3 { margin-top: 1.5em; margin-bottom: .5em; }
.note-content h1 { font-size: 1.6rem; }
.note-content h2 { font-size: 1.3rem; border-bottom: 1px solid var(--border); padding-bottom: .3em; }
.note-content p { margin: .75em 0; }
.note-content a { color: var(--link); text-decoration: none; }
.note-content a:hover { text-decoration: underline; }
.note-content ul, .note-content ol { padding-left: 1.5em; margin: .5em 0; }
.note-content li { margin: .3em 0; }
.note-content blockquote {
  border-left: 3px solid var(--accent); padding: .25em 1em;
  margin: 1em 0; color: var(--text-muted); background: var(--bg-alt);
  border-radius: 0 var(--radius) var(--radius) 0;
}
.note-content pre {
  background: var(--code-bg); padding: 1em; border-radius: var(--radius);
  overflow-x: auto; margin: 1em 0; font-family: var(--mono); font-size: .9rem;
  border: 1px solid var(--border);
}
.note-content code:not(pre code) {
  background: var(--code-bg); padding: .15em .4em; border-radius: 4px;
  font-family: var(--mono); font-size: .9em;
}
.note-content table { width: 100%; border-collapse: collapse; margin: 1em 0; }
.note-content th, .note-content td { border: 1px solid var(--border); padding: .5em .75em; text-align: left; }
.note-content th { background: var(--bg-alt); }
.note-content img { max-width: 100%; border-radius: var(--radius); }

/* backlinks */
.links-section { margin-top: 3rem; padding-top: 1.5rem; border-top: 1px solid var(--border); }
.links-section h2 { font-size: 1.2rem; margin-bottom: .75rem; }
.link-list { display: flex; flex-wrap: wrap; gap: .4rem; list-style: none; }
.link-list li a {
  display: inline-block; padding: .3rem .75rem; background: var(--bg-alt);
  border: 1px solid var(--border); border-radius: 999px;
  text-decoration: none; color: var(--text); font-size: .9rem;
  transition: .15s;
}
.link-list li a:hover { border-color: var(--accent); color: var(--accent); }

.empty-hint { color: var(--text-muted); font-style: italic; }

/* footer */
footer {
  text-align: center; padding: 2rem; color: var(--text-muted);
  font-size: .85rem; border-top: 1px solid var(--border); margin-top: 3rem;
}

#back-to-top {
  display: none; position: fixed; bottom: 2rem; right: 2rem;
  width: 40px; height: 40px; border-radius: 50%; border: 1px solid var(--border);
  background: var(--bg-card); color: var(--text); cursor: pointer;
  font-size: 1.2rem; box-shadow: var(--shadow); z-index: 50;
}
#back-to-top:hover { border-color: var(--accent); color: var(--accent); }

/* highlight.js compatibility */
.highlight .hll { background-color: #ffc; }
.highlight .c { color: #6a737d; font-style: italic; } /* Comment */
.highlight .k { color: #d73a49; } /* Keyword */
.highlight .s { color: #032f62; } /* String */
.highlight .n { color: #24292e; } /* Name */
.highlight .o { color: #d73a49; } /* Operator */

@media (max-width: 600px) {
  main { padding: 0 1rem; }
  .note-grid { grid-template-columns: 1fr; }
  nav { padding: .5rem; }
  .search-wrap { max-width: 100%; }
}
"""
