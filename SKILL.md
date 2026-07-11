---
name: deaify
description: Use when asked to deaify text or strip AI-isms (ChatGPTisms, AI writing tells) from prose such as READMEs, docs, code comments, commit or MR/PR descriptions, so machine-written text reads as human-written per the Writing Style rules in ~/AGENTS.md. Triggers include "deaify", "remove AI-isms", "de-AI this", "make this sound less like AI".
---

# Skill: Deaify (remove AI-isms)

Strip AI writing tells so prose reads as human-written. The source of truth for the AI-ism list is the **Writing Style** section of `~/AGENTS.md`; re-read it each run, it evolves. `scan.py` encodes those patterns; the judgment is yours.

## When to use

- The user says "deaify", "remove AI-isms", "de-AI this", "sounds like AI".
- Cleaning a README, docs, code comments, or a commit / MR / PR description before shipping.

## Procedure

1. **Scan.** `python3 scan.py <files-or-dirs>` prints a `file:line:category:snippet` inventory. It is read-only and exits non-zero while any em/en dash remains, so it can gate a verify loop. Dirs default to `*.md` (`--ext md,txt` to widen).
2. **Judge** each hit against the table below. Read the whole line in context; most word-category hits are legitimate.
3. **Fix.** For bulk mechanical swaps (em dashes), use a small script that asserts each old string occurs the expected count before replacing, then re-scan. Never blind-`sed` a shared glyph.
4. **Verify.** Re-run the scan (`emdash`/`endash` must be 0), confirm code fences stay balanced, run the repo's build/test/lint if any, and read the diff.

## Fix vs keep (this is the whole job)

| Fix | Keep |
| --- | --- |
| Em/en dashes and faux em dash (` -- ` as punctuation): rewrite as comma, colon, semicolon, or period; number ranges become a hyphen | Executable code and CLI flags (`npm test -- --runInBand`, `# EVOLVE-BLOCK-START`), and arrows (`->`, `→`) |
| Hype words, throat-clearing openers, tour-guide transitions, grandiose closers, marketing nouns (full list in `~/AGENTS.md`) | Technical terms that collide with a hype word ("test harness", not "harness the power of") |
| Inflated "not just X, but Y" and "it's not about X, it's about Y" see-saws: lead with the positive and state it plainly | A concrete "not just X" qualifier that carries real meaning, not empty emphasis |
| Rule-of-three padding and false parallelism | Anything inside quotes or verbatim excerpts (tweets, user quotes), plus data, fixtures, and schemas |

The scanner over-reports the word categories on purpose. Em and en dashes are the only near-certain tells; everything else needs a human call. When a hit is legitimate, leave it and move on.

## Optional: open a draft PR

If asked to ship it as a PR: branch `docs/remove-ai-isms`, commit `docs: remove AI-isms from <target>`, push to a fork when you lack write access, open a **draft** PR, and return the URL. Keep the body free of the glyphs you removed, factual, and attributed by model name. Use the user's GitHub identity only because opening the PR is the explicit ask.

## Common mistakes

- Global-replacing every em dash with one punctuation mark instead of choosing per sentence.
- Editing inside code blocks or quotes.
- Deleting a meaningful qualifier or term because it matched a keyword.
- Converting arrows or a shell `--` flag separator.
- Skipping the re-scan and the code-fence balance check.

## Files

- `scan.py`: read-only AI-ism scanner. `--format json` for machine output, `--ext` for dir walks. Run with `--help`.
