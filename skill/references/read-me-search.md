# SilverBullet Read-Me search and alignment reference

Reading `Read-Me/` is a bounded retrieval workflow that aligns any agent or capability plugin (such as `book-reading`) with how the user thinks, which mental models hold (`working` / `solid`), and where open conceptual tensions live (`status: open`). It stays strictly scoped to `Read-Me/` and never leaks into `Knowledge/` or system content.

## Root boundary

- Scope every query and listing to `Read-Me/` (or one of its two subdirectories: `Read-Me/Thinking/` and `Read-Me/Models/`).
- Never expand silently into `Knowledge/`, `Library/`, `Repositories/`, or plug code when `Read-Me/` returns empty.
- Treat `Knowledge/` and `Read-Me/` as separate roots with separate contracts. If a task needs cross-repo engineering methods, run a separate `Knowledge/` search (`references/search.md`) rather than mixing scopes.

## Alignment read sequence

For general alignment (for example at the start of a long-form reading or design session):

1. **Load `Read-Me/Thinking/` baseline**: enumerate `Read-Me/Thinking/` via `sb fs ls Read-Me/Thinking --glob '*.md' --json` (or SLIQ `p.name:startsWith("Read-Me/Thinking/")`) and read its bounded set of slow-changing meta-cognition pages.
2. **Retrieve task-relevant `Read-Me/Models/`**: select the engine from the table below and read every candidate page before relying on it. Adapt alignment behavior to each page's `status` (`open`: co-construct from tension; `working`: use user's framing while probing breakdown boundaries; `solid`: treat as shared premise/springboard).

| Request shape | Engine | First action |
| --- | --- | --- |
| Baseline meta-cognition (`Thinking/`) | `fs ls` or SLIQ | List `Read-Me/Thinking/` and read bounded pages |
| Concept phrase, analogy, tension, or domain term | Silversearch | Run `silversearch.search` and keep only hits whose `name` starts with `Read-Me/` |
| Active conceptual frontier (`status: open`) or exact metadata filter | SLIQ | Discover schema with `sb describe page --json`, then query `index.pages()` with `p.name:startsWith("Read-Me/Models/")` |
| Phrase plus exact subdirectory or `status` | SLIQ then `fs read`, or Silversearch `singleFilePath` | Narrow `Read-Me/` candidates via SLIQ, then read body or confirm with exact `.md` `singleFilePath` |
| Runtime or Silversearch unavailable | `fs ls` and `fs read` | Classify `index_unavailable` and enumerate bounded Markdown files under `Read-Me/` |

## Query patterns

```bash
# Enumerate Read-Me/ pages via filesystem API (works without Runtime)
sb fs ls Read-Me --recursive --glob '*.md' --json
sb fs ls Read-Me/Thinking --glob '*.md' --json

# Structured query via SLIQ (discover live fields with `sb describe page --json` first)
sb query 'from p = index.pages() where p.name:startsWith("Read-Me/") select p.name, p.status, p.lastModified' --json
sb query 'from p = index.pages() where p.name:startsWith("Read-Me/Models/") and p.status == "open" select p.name, p.status, p.lastModified' --json

# Lexical recall via Silversearch (filter returned hits to `Read-Me/` before reading)
sb eval 'silversearch.search("distinctive concept", {silent=true})' --json
sb eval 'silversearch.search("distinctive concept", {silent=true, singleFilePath="Read-Me/Models/example-model.md"})' --json
```

`singleFilePath` requires the Space-relative Markdown path including `.md`; an empty result from a path missing `.md` is a path-format miss to correct once. Project only stable Silversearch fields (`name`, `score`, `matches`, `excerpts`, `basename`), drop any hit outside `Read-Me/`, and read each retained page with `sb fs read` before citing it as evidence.

## Feedback normalization and fallback

Apply the shared CLI exit-code mapping in `references/sb-cli.md`:

- Exit 0 with `{}`, `[]`, or `count: 0` is `empty`, never a Runtime outage.
- Exit 7 from `fs ls --limit` means truncated listing: paginate or remove `--limit` before concluding.
- Unavailable Runtime or missing Silversearch plug is `index_unavailable`: fall back to bounded `sb fs ls Read-Me --recursive --glob '*.md' --json` plus `sb fs read`.
- Exit 2, 4, 5, 6, or 8 (or a nil `syscall` exit 1 `query_error`) is an operational condition, not evidence that `Read-Me/` is empty.

## One controlled relaxation

After a valid `empty` result, change at most one thing while strictly preserving the `Read-Me/` boundary:

- Broaden one search term or drop an exact phrase quote, or
- Drop a `status` filter (for example `status == "open"`) or widen from `Read-Me/Models/` to all of `Read-Me/`, or
- Switch engine once (for example Silversearch -> SLIQ or bounded `fs ls` within `Read-Me/`).

Never expand into `Knowledge/` or the whole Space on an empty `Read-Me/` query. If the second attempt is also empty, return:

```yaml
status: no_evidence
scope: Read-Me/
attempts: 2
evidence: []
next: proceed_without_prior_read_me_or_ask_user_for_alignment
```

## Candidate evidence

Read every candidate page before answering or adapting behavior, and retain this normalized evidence shape:

```yaml
path: Read-Me/Models/example-model.md
subdir: Models
title: The first H1
kind: model
status: working # open | working | solid; omitted for thinking pages
updated: 2026-12-23T00:00:00Z
anchor: "the paragraph or section that informs alignment"
reason: "matched concept phrase within Read-Me/Models/"
```
