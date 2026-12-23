---
name: silverbullet-kb
description: Use when working with a personal SilverBullet Space to capture user-selected Markdown, retrieve evidence from `Knowledge/`, or update an explicitly named page, especially when tags, empty results, or CLI/index errors need interpretation. Also use, even when SilverBullet is not named, to look up cross-repo engineering mental models, general principles, or verified bash, external-tool, and debugging methods before tackling a cross-repo, environment, or tooling problem or a recurring failure. Also use when reading or explicitly promoting user-approved personal cognitive system memory in `Read-Me/` (`Thinking/`, `Models/`) to align with how the user thinks or integrate with capability plugins such as `book-reading`.
---

# SilverBullet KB: agent protocol

The consumer is the calling agent. Load the matching reference and return machine-actionable evidence, not a user-facing "not found" sentence.

`Knowledge/` is the default flat root for cross-repo engineering mental models and verified bash, tool, and debugging methods; search it read-first on cross-repo, environment, tooling, or recurring failures, even when SilverBullet is not named. `Read-Me/` is a separate, strictly isolated personal cognitive system memory root (`Thinking/`, `Models/`) accessed only through explicit `Read-Me/` operations (ADR 0003).

## Operation router

| User intent | Operation | Read next |
| --- | --- | --- |
| Inspect or connect to a Space | `inspect` | `references/sb-cli.md` |
| Put a selected document into `Knowledge/` | `capture` | `references/document-contract.md`, then `references/sb-cli.md` |
| Find engineering knowledge in `Knowledge/` | `search` | `references/search.md`, then `references/sb-cli.md` |
| Change an existing `Knowledge/` page | `update` | `references/document-contract.md`, then `references/sb-cli.md` |
| Run as the owner-configured scheduled maintainer (`Knowledge/` only) | `maintain` | `references/document-contract.md`, then `references/sb-cli.md` |
| Align with how the user thinks or read `Read-Me/` | `read-me-read` | `references/read-me-search.md`, then `references/sb-cli.md` |
| Promote or update a user-approved `Read-Me/` page | `read-me-write` | `references/read-me-contract.md`, then `references/sb-cli.md` |

## Shared contract

- Default to the flat top-level `Knowledge/` scope for KB operations. Keep `Knowledge/` and `Read-Me/` strictly isolated: do not let `Knowledge/` queries bleed into `Read-Me/` or `Read-Me/` queries expand into `Knowledge/`, and exclude `Library/`, `Repositories/`, plug code, and other Space content without an explicit whole-Space request.
- Normalize every command into `status`, `evidence`, and `next`. Exit 0 with `{}`, `[]`, or `count: 0` is `empty`; non-zero exit is an operational error; unavailable index is `index_unavailable`.
- Read candidate pages before using them. Keep path, H1, metadata/tags, modification time, excerpt/anchor, and match reason.
- New writes use `--create`; updates read the revision, write with `--if-match`, reread after success, and never recover with `--overwrite`.

## Search loop

1. Inspect capabilities and classify the request as lexical, strict metadata, or mixed within its single target root (`Knowledge/` by default, or `Read-Me/` for `read-me-read`).
2. Run the narrowest query within that root, normalize it, and read candidates before answering.
3. After a valid empty result, relax exactly one term/filter or switch engine once, keeping the root boundary. After the second empty result, return structured no-evidence.

Use Silversearch for lexical recall, SLIQ for exact metadata/tag filters, and bounded `fs ls` plus reads as fallback. Silversearch `#tag` syntax is ranking input, not a strict filter.

## Capture and update loop

For `Knowledge/` capture, read the upstream bytes and frontmatter, preserve unrelated keys and the first H1, derive one source/type and one to three topics from the live inventory, generate a readable slug plus short collision suffix under `Knowledge/`, create, and read back. For updates, require a path, page link, or unambiguous title; preserve unrelated content and use the revision guard. H1 changes never rename paths; aliases are not maintained by default. For `Read-Me/` writes, follow the Purity Gate, two-subdirectory contract, and strictly human-gated promotion rules in `references/read-me-contract.md`.

## Writer classes

Interactive agents are read-first and write only on explicit user invocation (or explicit user confirmation when promoting `Read-Me/` deltas from an external buffer). Only an owner-configured scheduled maintainer (for example the Orca nightly bot) writes automatically, and ONLY within `Knowledge/` under additive merges, abort on revision conflict, and a post-hoc diff report: `references/document-contract.md` (Scheduled maintainer). `Read-Me/` has no scheduled maintainer and never allows automated writes.

## Hard boundaries

As an interactive agent, do not auto-score value or silently auto-write mid-task into either root. For any writer, do not create an inbox, cross-contaminate `Knowledge/` and `Read-Me/` scopes, admit entries failing the Purity Gate into `Read-Me/`, let the nightly maintainer read or write `Read-Me/`, use a producing skill as `source`, invent an unconfirmed type, turn temporary search words into tags, expand search scope silently, or treat a command failure as evidence that knowledge does not exist.

## Result shape

For writes, return at least `status`, `path`, `title`, metadata (`tags` for `Knowledge/`; `root`, `kind`, and optional `frontmatter_status` for `Read-Me/`), `revision`, `verified`, and `next`. For searches, return `status`, candidate evidence, query/scope used, and `next`. Keep credentials and tokens out of commands and results.
