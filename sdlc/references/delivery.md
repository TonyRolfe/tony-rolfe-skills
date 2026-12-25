# From design to working increments

## 6 · Technical specification and delivery plan

Verify the approved SRS, impact decision and any applicable review findings. Synthesize the user-visible outcome, requirement IDs, implementation decisions, interfaces and integration points, acceptance criteria, test strategy, compatibility, migrations, exclusions and open risks. Check that a new implementer could proceed without guessing a product decision. For small work a linked plan section suffices.

Keep drafting local. This is the earliest phase for authorized technical spec publication. Check [helpers](helpers.md) before using a publishing workflow. Follow the [operation log](project-state.md) for publication. Link the authoritative spec instead of creating competing copies.

### Plan the work

Inspect tracker conventions, existing epics, issues, milestones and real blocking relationships. Choose a sequence of independently verifiable end-to-end behaviors. For each slice name the outcome, originating IDs, dependencies, affected contracts, acceptance checks and evidence expected. Plan compatible expand, migrate and contract steps for breaking changes. Distinguish unresolved decisions from implementation tasks.

Check dependencies for cycles and false blockers. Identify work that can run concurrently. Link every MVP ID to implementation and verification paths. Use local stable slice IDs when a tracker is unavailable or publication is outside scope. When authorized, reuse or create appropriate epics, milestones and issues in dependency order, then verify actual links and blockers. For authorized delivery, continue directly to implementation once prerequisites are met.

## 7 · Implementation

- Respect project instructions, delivery plan, branch model and test commands. Verify prerequisites and current ownership. For multiple workers read [context management](context-management.md).
- Build one verifiable increment at a time. Where appropriate demonstrate a failing behavior through a public interface, implement the smallest complete fix, run the check again and refactor under tests. Use representative synthetic fixtures. Preserve existing contracts and data. Test migrations and recovery. Update documentation alongside behavior.
- Reproduce defects, isolate the cause, add regression coverage and recheck the original symptom. Resolve technical blockers independently. Escalate only decisions outside authority.
- Inspect the diff, run relevant checks and record results against the candidate. Manage branches and PRs under applicable authorization. Include scope, IDs, observed evidence, limitations and recovery in the PR. Check automatic effects and gates before pushing or merging. Apply [verification](acceptance.md) before reporting readiness. Reconcile merge and closure separately. Continue ready slices until the requested scope is verified or blocked.
