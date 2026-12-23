# SilverBullet Read-Me document and write contract

`Read-Me/` is a dedicated top-level Personal Cognitive System Memory root ("a README of the user") in the same SilverBullet Space as `Knowledge/`. It stores only durable, high-purity cognitive alignment records across tasks. It never uses `Knowledge/`'s flat engineering `source/`/`type/`/`topic/` schema and never permits automated or scheduled writes (ADR 0003).

## Root isolation

- Store pages only under the two fixed subdirectories: `Read-Me/Thinking/` and `Read-Me/Models/`. Do not create a separate `Frontier/` directory, do not create book-titled, author-titled, or source-centered folders, and do not nest deeper subdirectories.
- Keep `Read-Me/` strictly isolated from `Knowledge/`. Engineering experience and CLI/debugging procedures belong in `Knowledge/` (`references/document-contract.md`), never in `Read-Me/`.
- The scheduled nightly maintainer (`kb-nightly-distill`) is strictly forbidden from reading, searching, distilling into, or writing `Read-Me/`.

## Purity Gate (mandatory admission test)

Every candidate create or update must pass the six-month cross-task Purity Test before any write command runs:

> Six months from now, in a completely different task, will this record still help an agent align with how the user thinks, avoid redundant explanations, or locate the user's real conceptual frontier?

| Candidate class | Decision | Destination |
| --- | --- | --- |
| Cross-context reasoning style, lenses, epistemic bar, anti-patterns, problem gravity | Admit | `Read-Me/Thinking/` |
| Unresolved conceptual tension, pre-model gap, or durable mental model (with breakdown boundary) | Admit | `Read-Me/Models/` |
| Transient project/task facts, repo architecture, or session history | Reject | Hindsight (`coding-agent::<repo>` / shared bank) |
| Cross-repo operational CLI, tooling, or debugging methods | Reject | `Knowledge/` (`references/document-contract.md`) |
| Raw PDFs, web dumps, generic book summaries, page progress, situational reading intent, raw Q&A logs | Reject | Local plugin cache or ephemeral session state outside SilverBullet |

When a candidate fails the Purity Test, stop without writing and return:

```yaml
status: rejected_purity_gate
root: Read-Me/
route_to: hindsight | Knowledge/ | local_plugin_cache
reason: "brief reason the candidate fails the six-month cross-task test"
next: route_candidate_outside_read_me_or_distill_further
```

## Subdirectory contracts

Preserve unrelated frontmatter keys, values, and existing human-authored prose on every edit. Preserve the first H1 as display title; H1 edits never rename storage paths.

### `Read-Me/Thinking/<kebab-slug>.md`

Slow-changing meta-cognition: how the user enters and models new problems, preferred lenses, epistemic bar (what counts as convincing), alignment anti-patterns, and recurring cross-domain problem gravity. Keep the set small and curated; no state machine is needed.

```yaml
---
kind: thinking
---
```

### `Read-Me/Models/<kebab-slug>.md`

Personal concept and mental-model map, holding both working/solid mental models and their conceptual frontier in a single file along one three-state lifecycle (`open -> working -> solid`). Keeping model and frontier in one entity prevents cross-directory dual-write drift under non-transactional edits.

```yaml
---
kind: model
status: working # open | working | solid
provenance: # optional lightweight lookup pointer; omit when unneeded
  - CDtutorial#p.14
---
```

Each `status` maps directly to how a calling agent aligns with the user:

| `status` | Cognitive state | Agent alignment behavior |
| --- | --- | --- |
| `open` | Unresolved conceptual tension, pre-model gap, or inter-model clash where current intuition fails | Do not assume mastery or dump textbook answers; explore the tension with counterexamples and co-construct a model |
| `working` | Newly formed model that feels plausible but remains fragile | Talk in the user's framing, proactively probe breakdown boundaries, and watch for regression to prior intuition |
| `solid` | Internalized, transfer-verified model | Treat as a shared premise and use directly as an analogy springboard without re-explaining |

Keep body sections lean and tailored to agent alignment (never pad empty sections):

- First H1 display title.
- When `status: open`: concise statement of the unresolved tension or gap and why existing intuition breaks down.
- When `status: working` or `solid`:
  - **User framing / bridging mechanism**: concise formulation in the user's own grammar so agents match how the user thinks.
  - **Breakdown boundary / open edge**: where the analogy or model stops holding, including any newly exposed frontier on this model (keep it here rather than duplicating it into a second page).
  - **Prior intuition overturned** (optional, high-value): the misconception or naive framing this model replaced (prevents belief snap-back).
- Express concept topology through natural prose and native SilverBullet `[[links]]` (for example, explaining in prose how one model refines or clashes with `[[Read-Me/Models/other-model]]`); do not maintain parallel typed YAML relation arrays.

As understanding progresses, evolve the same page in place via `--if-match` (`open -> working -> solid`) so the original confusion naturally becomes "Prior intuition overturned" in body and Git history. Create a separate `status: open` page under `Read-Me/Models/` only for a pre-model gap or inter-model tension that does not belong to an existing model's breakdown boundary.

## Strictly human-gated writes

`Read-Me/` has no automated writer class. Write only when either:

1. The user explicitly invokes a create or update targeting `Read-Me/`, or
2. The user explicitly confirms distilled candidate delta(s) promoted from an external capability buffer (such as `book-reading`).

Never silently auto-write mid-task, even after a sharp insight or reading breakthrough. Buffer unapproved candidates externally until the user reviews and approves them.

### Create (`--create`)

Validate the Purity Gate, target subdirectory (`Thinking/` or `Models/`), frontmatter fields, and H1, then create with:

```bash
sb fs write 'Read-Me/Models/example-model.md' --create --file /tmp/read-me-page.md
```

If `--create` hits an existing path, stop and confirm whether the user intended to update that existing page; if creating a genuinely distinct page with a colliding slug, append a short suffix (`Read-Me/Models/example-model--a7f3.md`) and retry `--create`. Never turn create into a silent merge or `--overwrite`. Read back with `sb fs read` and `sb fs stat --json` to verify path, H1, frontmatter, and revision.

### Update (`--if-match`)

Require explicit target identification (path, wikilink, or unambiguous title). Read exact bytes and revision first:

```bash
sb fs stat 'Read-Me/Models/example-model.md' --json
sb fs read 'Read-Me/Models/example-model.md'
sb fs write 'Read-Me/Models/example-model.md' --if-match '"opaque-revision"' --file /tmp/read-me-updated.md
```

Preserve unrelated frontmatter keys and existing human-authored prose. Exit 5 means the page changed after the read: reread and reapply only when the requested edit remains unambiguous; otherwise stop with `status: revision_conflict`. Never blindly retry or use `--overwrite`. Read back and stat the final page after a successful write.

### Write result shape

```yaml
status: created | updated | revision_conflict | rejected_purity_gate
root: Read-Me/
kind: thinking | model
path: Read-Me/Models/example-model.md
title: The first H1
frontmatter_status: working # open | working | solid; omitted for thinking pages
revision: '"opaque-revision"'
verified: true
next: continue_task
```

## Capability plugin integration (`book-reading` and peers)

Capability plugins consume and feed `Read-Me/` through this two-phase boundary:

1. **Read-only alignment**: before or during work, run `read-me-read` (`references/read-me-search.md`) to load `Read-Me/Thinking/` and relevant `Read-Me/Models/` pages (including `status: open` frontier entries).
2. **External buffering and human-gated promotion**: keep raw source files, reading progress, situational reading intent, and draft cognitive deltas in local plugin storage outside SilverBullet. Present Purity-Gate-filtered candidate deltas to the user and invoke `read-me-write` only after explicit user confirmation.
