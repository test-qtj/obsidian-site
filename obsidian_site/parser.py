"""Parse an Obsidian vault: markdown files, frontmatter, wiki-links, and backlinks."""

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

import frontmatter
import yaml


@dataclass
class Note:
    """A single note from the vault."""

    slug: str                 # URL-safe identifier (filename without .md)
    title: str                # Display title (from frontmatter or filename)
    source_path: Path         # Original file path relative to vault root
    content: str              # Raw markdown (after extracting frontmatter)
    html: str                 # Rendered HTML
    tags: list[str] = field(default_factory=list)
    links: list[str] = field(default_factory=list)       # outgoing [[links]]
    backlinks: list[str] = field(default_factory=list)   # incoming notes that link here
    created: Optional[str] = None
    modified: Optional[str] = None

    @property
    def url(self) -> str:
        return f"/{self.slug}.html"


WikiLinkPattern = re.compile(r"\[\[([^\]|#]+)(?:[|#][^\]]+)?\]\]")


def slugify(filename: str) -> str:
    """Convert a filename to a URL-safe slug."""
    name = Path(filename).stem
    # Replace spaces and special chars with hyphens
    slug = re.sub(r"[^\w\s-]", "", name).strip().lower()
    slug = re.sub(r"[-\s]+", "-", slug)
    return slug or "untitled"


def extract_wiki_links(text: str) -> list[str]:
    """Extract [[Target|Alias]] targets from text. Returns clean target slugs."""
    targets = []
    for match in WikiLinkPattern.finditer(text):
        target = match.group(1).strip()
        targets.append(slugify(target))
    return targets


def convert_wiki_links_to_md_links(text: str) -> str:
    """Convert Obsidian [[wiki-links]] to standard markdown links."""
    def replacer(match):
        target = match.group(1).strip()
        slug = slugify(target)
        # Extract alias if present: [[Target|Alias]]
        full = match.group(0)
        alias_match = re.match(r"\[\[[^|#]*\|([^\]]+)\]\]", full)
        display = alias_match.group(1).strip() if alias_match else target
        return f"[{display}](/{slug}.html)"

    return WikiLinkPattern.sub(replacer, text)


def extract_tags(fm_tags) -> list[str]:
    """Normalize frontmatter tags into a list of strings."""
    if not fm_tags:
        return []
    if isinstance(fm_tags, str):
        return [t.strip() for t in fm_tags.split(",") if t.strip()]
    if isinstance(fm_tags, list):
        return [str(t).strip() for t in fm_tags if str(t).strip()]
    return []


def parse_vault(vault_path: str | Path, ignore_patterns: list[str] | None = None) -> dict[str, Note]:
    """Walk a vault directory and parse all notes. Returns {slug: Note} dict."""
    vault = Path(vault_path)
    if not vault.is_dir():
        raise NotADirectoryError(f"Vault path not found: {vault_path}")

    if ignore_patterns is None:
        ignore_patterns = [".git", ".obsidian", ".trash", "node_modules",
                           "_site", "public", ".DS_Store", "__pycache__",
                           ".github", "templates", "attachments"]

    raw_notes: dict[str, dict] = {}

    # --- Pass 1: read all markdown files ---
    for md_file in sorted(vault.rglob("*.md")):
        # Skip ignored directories
        if any(p in md_file.parts for p in ignore_patterns):
            continue

        rel_path = md_file.relative_to(vault)
        slug = slugify(md_file.name)

        try:
            post = frontmatter.load(md_file)
        except Exception:
            continue  # skip unreadable files

        fm = post.metadata
        raw_md = post.content or ""

        raw_notes[slug] = {
            "title": fm.get("title", md_file.stem),
            "source_path": rel_path,
            "raw_md": raw_md,
            "tags": extract_tags(fm.get("tags")),
            "created": str(fm.get("created", "")),
            "modified": str(fm.get("modified", "")),
        }

    # --- Pass 2: build links and backlinks ---
    notes: dict[str, Note] = {}
    # First, build outgoing links for every note
    for slug, raw in raw_notes.items():
        links = extract_wiki_links(raw["raw_md"])
        raw["links"] = [l for l in links if l in raw_notes]  # only real notes
        notes[slug] = Note(
            slug=slug,
            title=raw["title"],
            source_path=raw["source_path"],
            content=raw["raw_md"],
            html="",  # filled by generator
            tags=raw["tags"],
            links=raw["links"],
            created=raw["created"],
            modified=raw["modified"],
        )

    # Then, compute backlinks by reversing the link graph
    for note in notes.values():
        for target_slug in note.links:
            if target_slug in notes:
                notes[target_slug].backlinks.append(note.slug)

    # Deduplicate backlinks
    for note in notes.values():
        note.backlinks = sorted(set(note.backlinks))

    return notes
