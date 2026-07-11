#!/usr/bin/env python3
"""Scan prose for AI-isms (AI writing tells) and print a file:line inventory.

Read-only: never edits. It flags *candidates* for a human/agent to judge, since
many word-level matches are legitimate in context. Em/en dashes and faux em
dashes are near-certain tells in a code repo and are always flagged; word
categories are flagged only outside fenced/inline code, where they are prose.

Source of truth for the AI-ism list is the "Writing Style" section of
~/AGENTS.md. This scanner operationalizes it; re-read AGENTS.md when it changes.

Usage:
  scan.py FILE [FILE ...]        # scan given files
  scan.py DIR [DIR ...]          # walk dirs for *.md (override with --ext)
  scan.py . --ext md,markdown,txt
  scan.py README.md --format json
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

EM = "\u2014"  # em dash (U+2014)
EN = "\u2013"  # en dash (U+2013)

# Word/phrase categories. Case-insensitive, word-boundaried where sensible.
# Many are legitimate in context (e.g. "harness" as a test harness); the
# scanner flags, the reviewer decides.
PHRASES = {
    "hype": [
        r"seamless", r"robust", r"powerful", r"cutting[- ]edge", r"game[- ]chang\w*",
        r"elegant", r"delightful", r"comprehensive", r"leverage", r"utiliz\w+",
        r"crucial", r"vital", r"essential", r"significantly", r"effortless",
        r"holistic", r"streamlin\w+", r"best[- ]in[- ]class", r"state[- ]of[- ]the[- ]art",
    ],
    "marketing": [
        r"journey", r"realm", r"landscape", r"unlock", r"unleash", r"elevate",
        r"empower", r"supercharg\w*", r"harness", r"revolutioni\w+", r"delve",
        r"tapestry", r"testament", r"underscore", r"showcase", r"foster",
        r"navigate the complexities", r"ever[- ]evolving", r"in today's fast[- ]paced",
        r"take it to the next level", r"transform",
    ],
    "opener": [
        r"it's worth noting", r"it is worth noting", r"important to note",
        r"keep in mind", r"as you can see", r"simply put", r"in essence",
        r"at its core", r"needless to say", r"that said",
    ],
    "transition": [
        r"let's dive", r"let's explore", r"in this section", r"now that we've",
        r"without further ado",
    ],
    "closer": [
        r"in conclusion", r"in summary", r"\bultimately\b", r"at the end of the day",
    ],
    "not-just": [
        r"not just\b", r"not only\b", r"isn't just", r"is not just", r"more than just",
        r"it's not about", r"it is not a\b", r"rather than just",
    ],
}
COMPILED = {cat: [re.compile(p, re.IGNORECASE) for p in pats] for cat, pats in PHRASES.items()}

# Faux em dash: " -- " used as punctuation (not a CLI flag separator).
DOUBLE_HYPHEN = re.compile(r"(?<!\S)--(?!\S)")
INLINE_CODE = re.compile(r"`[^`]*`")


def scan_text(text: str):
    """Yield (lineno, category, snippet) hits for one document."""
    in_fence = False
    for i, line in enumerate(text.split("\n"), 1):
        stripped = line.lstrip()
        if stripped.startswith("```") or stripped.startswith("~~~"):
            in_fence = not in_fence
            continue

        # Dash tells: flag everywhere (arrows are → / ->, not em/en dashes).
        if EM in line:
            yield i, "emdash", line.strip()
        if EN in line:
            yield i, "endash", line.strip()

        if in_fence:
            continue

        # Prose-only categories: strip inline code first to cut false positives.
        prose = INLINE_CODE.sub("  ", line)
        if DOUBLE_HYPHEN.search(prose):
            yield i, "double-hyphen", line.strip()
        for cat, regexes in COMPILED.items():
            for rx in regexes:
                m = rx.search(prose)
                if m:
                    yield i, cat, f"[{m.group(0)}] {line.strip()}"
                    break


def iter_files(paths, exts):
    for raw in paths:
        p = Path(raw)
        if p.is_dir():
            for ext in exts:
                yield from sorted(p.rglob(f"*.{ext}"))
        elif p.is_file():
            yield p


def main():
    ap = argparse.ArgumentParser(description="Scan prose for AI-isms (read-only).")
    ap.add_argument("paths", nargs="+", help="files or directories")
    ap.add_argument("--ext", default="md", help="comma list of extensions when a dir is given (default: md)")
    ap.add_argument("--format", choices=["text", "json"], default="text")
    args = ap.parse_args()

    exts = [e.strip().lstrip(".") for e in args.ext.split(",") if e.strip()]
    results = []
    for f in iter_files(args.paths, exts):
        if ".git/" in str(f):
            continue
        try:
            text = f.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        for lineno, cat, snippet in scan_text(text):
            results.append({"file": str(f), "line": lineno, "category": cat, "snippet": snippet})

    if args.format == "json":
        print(json.dumps(results, indent=2))
    else:
        for r in results:
            print(f"{r['file']}:{r['line']}: {r['category']}: {r['snippet']}")
        counts = {}
        for r in results:
            counts[r["category"]] = counts.get(r["category"], 0) + 1
        summary = " ".join(f"{k}={v}" for k, v in sorted(counts.items())) or "none"
        print(f"\n# {len(results)} candidate(s): {summary}", file=sys.stderr)

    # Exit non-zero only when a near-certain tell (em/en dash) is present, so the
    # scanner can gate a "mechanical categories are clean" check in a loop.
    hard = sum(1 for r in results if r["category"] in ("emdash", "endash"))
    sys.exit(1 if hard else 0)


if __name__ == "__main__":
    main()
