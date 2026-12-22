# Parallel work and conversation changes

## Delegate bounded work

Use independent agents when available, appropriate and authorized. Keep one coordinator accountable for architecture, dependencies, shared records, integration and delivery. Separate independent exploration, review and verification from implementation. For parallel changes choose unblocked slices with disjoint write sets and stable contracts. Serialize overlapping edits or migrations. If delegation is unavailable, execute sequentially and disclose any missing independent review.

Give each worker a fresh context and a compact assignment with the baseline, IDs, source links, base commit, allowed paths, tests, authority, stop conditions and expected evidence. Use isolated worktrees or equivalent for concurrent changes. Track writer, branch, base, changes, status and unresolved effects. Keep shared tracker writes, merges, deployment and spending with the coordinator unless explicitly assigned within authority. Review returned diffs and evidence, integrate in dependency order, rerun checks on the combined candidate and preserve unmerged work.

## Transition safely

At phase boundaries, before large new workloads, or when context limits, repeated rereads or lost detail threaten continuity, decide whether to continue, delegate a bounded task or hand off. Prefer a verified checkpoint before exhaustion. If asked for a handoff, prepare it immediately. Avoid fixed token thresholds.

1. Stop issuing new work. Collect completed results and inspect active branches, uncommitted files, worker status and operations. Let safe in-flight work reach a checkpoint where possible. Record outstanding tasks, ownership and unknown outcomes. Never assume workers survived a session change or stopped writing.
2. Update durable project state and traceability first. Record unfinished edits and exact tests still needed. Preserve worktrees. For a transfer, create or refresh one sanitized [handoff](../assets/handoff.md) beside the record or in an authorized private location. If explicitly invoked and compatible, use the inspected `handoff` helper for a portable copy. Its temporary output cannot replace the durable checkpoint.
3. Give the owner a short progress summary, blockers and a copyable prompt such as `$sdlc Resume inventory from docs/sdlc/inventory/STATE.md`. End at a safe boundary when moving conversations. Do not claim a new session was created without evidence.

## Resume after transfer or interruption

Locate project state even if the temporary handoff is missing. If both are absent, reconstruct from verifiable artifacts and flag missing decisions. Apply [reconciliation](project-state.md), including active workers, claims, last pushes and partially completed operations. Treat the handoff as a pointer. Verify ownership before reassigning work. If uncertain, leave that slice untouched and advance independent authorized work. Reconcile changes from concurrent writers before updating shared records.
