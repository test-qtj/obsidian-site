"""CLI entry point for obsidian-site."""

import argparse
import io
import sys
from pathlib import Path

from .parser import parse_vault
from .generator import Generator


def _safe_print(*args, **kwargs):
    """Print to stdout, handling Windows encoding issues."""
    try:
        print(*args, **kwargs)
    except UnicodeEncodeError:
        # Fallback: strip non-ASCII or replace
        safe = " ".join(str(a).encode("ascii", errors="replace").decode("ascii") for a in args)
        print(safe, **kwargs)


def main():
    parser = argparse.ArgumentParser(
        prog="obsidian-site",
        description="🌱 Turn your Obsidian vault into a beautiful static website.",
        epilog="Example: obsidian-site ~/my-vault --output ./public --name \"My Garden\"",
    )
    parser.add_argument(
        "vault",
        help="Path to your Obsidian vault directory",
    )
    parser.add_argument(
        "--output", "-o",
        default="./site",
        help="Output directory for the static site (default: ./site)",
    )
    parser.add_argument(
        "--name", "-n",
        default="My Digital Garden",
        help="Site name / garden title (default: 'My Digital Garden')",
    )
    parser.add_argument(
        "--ignore", "-i",
        nargs="*",
        default=None,
        help="Additional directories to ignore",
    )
    parser.add_argument(
        "--version", "-v",
        action="version",
        version="obsidian-site 1.0.0",
    )

    args = parser.parse_args()

    vault_path = Path(args.vault).expanduser().resolve()
    output_path = Path(args.output).expanduser().resolve()

    if not vault_path.exists():
        _safe_print(f"[ERROR] Vault not found: {vault_path}", file=sys.stderr)
        sys.exit(1)

    _safe_print(f"[*] Parsing vault: {vault_path}")
    notes = parse_vault(vault_path, ignore_patterns=args.ignore)

    if not notes:
        _safe_print("[!] No markdown files found in the vault. Is the path correct?")
        sys.exit(1)

    _safe_print(f"[+] Found {len(notes)} notes")

    # Compute link stats
    total_links = sum(len(n.links) for n in notes.values())
    total_backlinks = sum(len(n.backlinks) for n in notes.values())
    _safe_print(f"[*] {total_links} links, {total_backlinks} backlinks")

    gen = Generator(notes, vault_name=args.name)
    gen.build(output_path)


if __name__ == "__main__":
    main()
