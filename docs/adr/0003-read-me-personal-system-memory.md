# ADR 0003: Add Read-Me/ personal cognitive system memory root alongside Knowledge/

Status: proposed

Extends: [ADR 0001](0001-agent-native-kb-boundaries.md), [ADR 0002](0002-scheduled-maintainer-boundary.md)

## Context

ADR 0001 established a flat top-level `Knowledge/` directory in the personal SilverBullet Space for cross-repo engineering experience and research, and ADR 0002 added a dedicated scheduled nightly maintainer scoped to `Knowledge/`. That corpus serves engineering methods and lived technical lessons well, but it does not model the user as a thinker across domains.

We now need a general-purpose, high-purity Personal Cognitive System Memory ("a README of the user") that any interactive agent across tasks can read to align with how the user thinks, avoid redundant explanations, and locate the user's real conceptual frontier. Capability plugins such as `book-reading` will consume this memory to calibrate long-form reading (PDFs, papers, textbooks) to the user and promote distilled, user-approved deltas back into it. Duplicating SilverBullet storage, search indexing, Git versioning, or `sb` CLI guards for a second knowledge root would create unnecessary operational overhead, whereas mixing personal meta-cognition into `Knowledge/` or letting the nightly engineering bot mutate it would corrupt both corpora.

## Decision

Introduce a second, strictly isolated top-level root `Read-Me/` in the same SilverBullet Space, sharing the existing SilverBullet server, Git history, Silversearch/SLIQ indexing, and `sb` CLI conditional-write primitives, while separating scope, taxonomy, admission criteria, and write authority from `Knowledge/`.

### 1. Strict root isolation

- `Knowledge/` remains the default retrieval and capture scope for general KB requests and the sole read/write scope of the scheduled nightly maintainer (`bot/skills/kb-nightly-distill/`).
- `Read-Me/` is accessed only through explicit `Read-Me/` operations. Default `Knowledge/` queries never bleed into `Read-Me/`, and `Read-Me/` queries never expand silently into `Knowledge/`, `Library/`, `Repositories/`, or plug code.
- The scheduled nightly maintainer MUST never read, search, distill into, or write `Read-Me/`.

### 2. Purity Gate

Every candidate entry for `Read-Me/` must pass the six-month cross-task Purity Test:

> Six months from now, in a completely different task, will this record still help an agent align with how the user thinks, avoid redundant explanations, or locate the user's real conceptual frontier?

Entries that fail this test are rejected (`rejected_purity_gate`) and routed elsewhere:

- Transient project facts, repo-specific architecture, and session history route to Hindsight.
- Cross-repo operational CLI, tooling, and debugging methods route to `Knowledge/`.
- Raw PDFs, web dumps, generic book or paper summaries, page-level reading progress, situational reading intent, and raw Q&A logs stay in external local plugin caches or ephemeral session state outside SilverBullet.

### 3. Minimal two-subdirectory taxonomy (single entity for models and their frontier)

Apply the **Agent Behavior Delta Test**: keep a directory or metadata field only when reading it measurably changes how an agent aligns with the user. Keep `Read-Me/` to exactly two reader-centered subdirectories (flat inside each subdirectory; no book-titled, author-titled, or source-centered trees):

- `Read-Me/Thinking/`: Slow-changing meta-cognition -- how the user enters and models new problems, preferred lenses, epistemic bar (what counts as convincing), alignment anti-patterns, and recurring cross-domain problem gravity. Requires no state machine.
- `Read-Me/Models/`: Personal concept and mental-model map, absorbing the conceptual frontier as the opening stage and boundary of the same entity rather than a separate folder. Each page carries a single three-state lifecycle (`status: open | working | solid`) grounded in Conceptual Change (Posner et al., 1982: Dissatisfaction -> Plausibility -> Fruitfulness) and mapped directly to agent alignment behavior:
  - `open`: Unresolved conceptual tension, pre-model gap, or inter-model clash where current intuition fails. Agent behavior: do not assume mastery or dump textbook answers; co-construct a model through counterexamples and boundary probes.
  - `working`: Newly formed model that feels plausible but remains fragile (vulnerable to illusion of explanatory depth and belief snap-back). Agent behavior: speak in the user's framing while proactively testing breakdown boundaries and watching for regression to prior intuition.
  - `solid`: Internalized, transfer-verified model. Agent behavior: treat as a shared premise and analogy springboard for harder concepts without re-explaining.

A single file evolves in place via `--if-match` (`open -> working -> solid`), so the original confusion naturally becomes the page's "Prior intuition overturned" record in body and Git history, and newly discovered breakdown boundaries stay on the same model page. Concept topology lives in natural prose with native SilverBullet `[[links]]` (no parallel typed YAML relation arrays), and lightweight `provenance` pointers (for example `CDtutorial#p.14`) are purely optional.

### 4. Strictly human-gated write boundary

Unlike `Knowledge/`, `Read-Me/` has no scheduled maintainer and no automated writer class. Every create or update requires either an explicit user invocation targeting `Read-Me/` or explicit user confirmation when promoting distilled candidate deltas from an external capability buffer (such as `book-reading`). All writes reuse the `sb` conditional-write invariants from ADR 0001: `--create` with path collision protection for new pages, `fs stat` + `fs read` + `--if-match` for updates, mandatory read-back verification, and `--overwrite` strictly forbidden.

### 5. Single-skill packaging with progressive disclosure

Keep `silverbullet-kb` as a single installed skill under `skill/` and disclose `Read-Me/` rules behind dedicated reference files (`skill/references/read-me-contract.md` and `skill/references/read-me-search.md`, sharing `skill/references/sb-cli.md`), with one concise `Read-Me/` trigger branch in `skill/SKILL.md`.

Trade-off rationale: keeping a single skill preserves the existing dotfiles two-verb intake contract (`~/.claude/skills/silverbullet-kb` and `~/.agents/skills/silverbullet-kb` -> `skill/`) with zero symlink migration, avoids paying a second always-loaded skill description in every session, shares `sb-cli.md` inside one symlinked directory without duplication, and keeps `Knowledge/` workflows free of `Read-Me/` prose through progressive disclosure. Capability plugins such as `book-reading` call `silverbullet-kb` with explicit `Read-Me/` operations (`read-me-read` for alignment, `read-me-write` only after user confirmation).

### 6. Conscious v0 deferrals (known pedagogical blind spots)

To keep the v0 schema lean without going blind to known learning dynamics, five concerns are explicitly tracked as conscious deferrals:

- Implicit misconceptions and belief snap-back are absorbed via an optional "Prior intuition overturned" section inside `Models/`.
- Declarative versus transfer gap is absorbed via the behavior-driven `status: open | working | solid` distinction on `Models/`.
- Concept topology is absorbed via natural prose and native SilverBullet `[[links]]`.
- Temporal decay and retrieval strength use Git history and modification time as a coarse proxy in v0.
- Situational reading intent is excluded from `Read-Me/` and belongs in ephemeral session state.

## Consequences

Any agent or capability plugin can read `Read-Me/` through bounded Silversearch, SLIQ, and `fs ls` fallbacks with normalized `status`, `evidence`, and `next` shapes without polluting `Knowledge/` or duplicating SilverBullet infrastructure. Collapsing frontier state into `Read-Me/Models/` eliminates cross-directory dual-write drift under non-transactional LLM edits, while SLIQ queries on `status: open` still surface the active conceptual frontier on demand. `Knowledge/` defaults, tags, and nightly maintainer behavior stay 100% backward-compatible.

## Alternatives rejected

- **Splitting `Read-Me/Frontier/` and `Read-Me/Models/` into two physical directories with two state machines**: rejected because a model's breakdown boundary is itself a frontier, and maintaining referential consistency across two directories without multi-file transactions causes stale `open` entries and boundary duplication under LLM maintenance.
- **Maintaining a 4-state scale (`frontier | plausible | tested | applied`) and typed YAML `relations` arrays**: rejected by the Agent Behavior Delta Test because `tested` vs. `applied` produces negligible change in agent alignment behavior, and typed YAML relation arrays duplicate prose `[[links]]` with extra drift risk.
- **Adding a sibling `read-me` skill in v0**: rejected because it adds a second always-loaded skill description to every session, changes the dotfiles symlink contract from two links to four, and either duplicates `sb-cli.md` or introduces fragile cross-skill relative paths.
- **Storing personal cognitive models under `Knowledge/` or letting the nightly maintainer distill into `Read-Me/`**: rejected because `Knowledge/`'s flat engineering tag contract and automated nightly merges conflict with `Read-Me/`'s reader-centered alignment contract and strictly human-gated Purity Gate.
- **Organizing `Read-Me/` by book, paper, or author**: rejected because source-centered trees optimize for archiving raw summaries rather than cross-task cognitive alignment; optional lightweight provenance pointers preserve traceability without fragmenting the taxonomy.
