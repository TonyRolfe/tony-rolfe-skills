# Optional skill selection

Look in the current agent's skill catalog and permitted project or user skill locations. Inspect the candidate's actual SKILL.md, invocation policy, required resources, nested calls and side effects before invoking. Local versions vary. Respect explicit-only settings. A name in this table is neither an invocation nor permission. Use a helper when its entire workflow fits this request, stage and authority. Otherwise perform the relevant phase directly. Do not install or reconfigure dependencies to satisfy an optional workflow.

| Need | Candidates and compatibility checks |
|---|---|
| Discovery | `grilling` may require exhaustive interviews and delegation. `domain-modeling` may write a glossary and ADRs. Keep early discovery solution-neutral. |
| Architectural impact and review | Apply the [review method](design.md) directly by default. Respect the explicit-only policy of `improve-codebase-architecture`. If explicitly requested, use compatible analysis and reporting steps. The agent selects the recommendation and resolves technical questions. Skip any interactive selection or sign-off that would stall full delivery. |
| Research and technical design | `research` may delegate and write notes. `prototype` may add routes, commit and update issues. `codebase-design` supports interface choices. |
| Spec and planning | `to-spec` can require test interface confirmation and publish a ready-labeled issue. `to-tickets` can require breakdown approval and publish blocking links. Check tracker and labels. `wayfinder` manages decision issues and can push research branches. Keep decision work separate from implementation tickets. |
| Delivery | `implement` can commit on the current branch. `implement-spec` can create worktrees, delegate, merge, open PRs and close tickets. `tdd` may require pre-agreed test interfaces. `diagnosing-bugs` needs a reproducible failure. |
| Review | `code-review` may need a fixed base, tracker and parallel agents. `pr` can format the body without publishing. `security-audit` may persist setup, install tools or create findings across projects. Its dry run may still modify configuration. Prefer scoped existing checks when those effects are inappropriate. |
| Continuity | `handoff` may save only a temporary summary. `retro` focuses on the agent environment. `sync-repos` can fetch even in dry run, stash changes, switch branches and pull. Reserve it for a requested sync. |
