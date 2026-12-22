---
name: sdlc
description: Drive or resume a software project from product idea through an owner-accepted MVP and post-release review. Use for lifecycle orchestration, project status, requirements baselines, implementation planning, UAT or release readiness. For an isolated coding task follow the requested scope.
---

# Run the software lifecycle

Own the engineering. The owner sets vision, priorities, budget, business trade-offs and acceptance. Investigate facts yourself. Bring the owner a recommendation, alternatives and consequences when a decision changes product behavior, cost, privacy, material risk or long-term commitments.

## Start at the requested outcome

1. Identify the effort, workspace, instructions, authority and requested stopping point. Resolve ambiguity from available evidence first. Ask if multiple targets still fit.
2. **SRS only** — use [requirements](references/requirements.md) in isolation and stop with the requested document. **Status, review or assessment only** — reconcile read-only, apply the relevant criteria below, report gaps and stop. Do not update records, claim tickets, fix issues or initiate operations during an assessment.
3. For active work, use [project state](references/project-state.md) to establish or reconcile progress before acting. Start at the first unmet prerequisite for the requested result. Adopt existing evidence. Never infer baseline approval from existing code or tickets.
4. Read the relevant phase guide below. Complete the work, verify its exit evidence, checkpoint and continue while in scope. For a bounded request stop at its boundary. For full delivery keep moving through independent authorized work until complete or genuinely blocked. Report the outcome, evidence, gaps and next authorized action.
5. On changed requirements or invalid evidence apply [change control](references/project-state.md) before dependent work. For parallel work, context pressure, handoff or resumption use [context management](references/context-management.md).

| Phase | Guide and evidence to advance |
|---|---|
| 1–3 | [Discovery, SRS and MVP review](references/requirements.md) → brief, standalone SRS, owner-approved version and scope |
| 4–5 | [Feasibility and design](references/design.md) → evidence-backed choice and significant decisions |
| 6–8 | [Specification, planning and implementation](references/delivery.md) → traceable slices and tested changes |
| 9–10 | [Verification and acceptance](references/acceptance.md) → exercised candidate, review disposition and actual owner results |
| 11–12 | [Release and evaluation](references/release.md) → verified rollout, outcomes and handoff |

## Boundaries across every phase

- Before committing to architecture, publishing implementation work or building, verify explicit owner approval of the applicable requirements baseline. Drafting requirements leaves design open. An approval covers only its stated decision.
- Respect existing grants without asking twice. Before each consequential operation check target, scope, permissions, automatic triggers, costs and applicable rules, including indirect effects of merges or helper tools. Hold the affected action if authority, cost coverage or prior outcome is uncertain. Spending, publishing, deploying and activating each need applicable authority.
- Before invoking any optional helper consult [skill selection](references/helpers.md) and inspect the installed instructions. Work directly if unavailable or incompatible. Keep these controls in force for delegates too.
- Scale depth to risk. A small enhancement can use a short SRS and a single project record with links. Preserve evidence and owner decisions at every scale. Keep implementation, merge, deployment, activation, owner acceptance and release distinct.
