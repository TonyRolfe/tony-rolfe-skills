---
name: sdlc
description: Drive or resume software delivery from idea and research through SRS approval, agent-led architecture and implementation, deployment and owner acceptance. Use for lifecycle orchestration, project status, requirements baselines, UAT or release readiness. For an isolated coding task follow the requested scope.
---

# Run the software lifecycle

The owner sets vision, priorities, budget and product constraints. **The SRS is the only routine human approval gate.** The agent owns architecture and code. Once the owner approves the SRS version and scope, decide technical trade-offs, record evidence and continue authorized work without requesting approval of the impact assessment, architecture review, design, plan or code. The owner evaluates the deployed outcome at acceptance.

## Start at the requested outcome

1. Identify the effort, workspace, instructions, authority and requested stopping point. Resolve ambiguity from available evidence first. Ask if multiple targets still fit.
2. **SRS only** — use [requirements](references/requirements.md) in isolation and stop with the requested document. **Status, review or assessment only** — reconcile read-only, apply the relevant criteria below, report gaps and stop. Do not update records, claim tickets, fix issues or initiate operations during an assessment.
3. For active work, use [project state](references/project-state.md) to establish or reconcile progress before acting. Start at the first unmet prerequisite for the requested result. Adopt existing evidence. Never infer baseline approval from existing code or tickets.
4. Read the relevant phase guide below. Verify exit evidence, checkpoint and continue while in scope. For full delivery keep moving through independent authorized work until complete or genuinely blocked. Report the outcome, evidence, gaps and next authorized action.
5. On changed requirements or invalid evidence apply [change control](references/project-state.md) before dependent work. For parallel work, context pressure, handoff or resumption use [context management](references/context-management.md).

## Delivery cycle

| Phase | Evidence and next step |
|---|---|
| 1 · Idea → Research | [Investigate](references/requirements.md) the problem, beneficiaries, current behavior, constraints and evidence. |
| 2 · SRS | Draft a standalone, versioned specification with measurable criteria. |
| 3 · Requirements approval | Record explicit owner approval of the SRS version and scope before selecting a solution, publishing implementation work or building. |
| 4 · Architectural impact? | [Assess impact](references/design.md) against the approved SRS. Record why. **Yes → 5. No → 6.** |
| 5 · Architecture review | The agent evaluates the affected architecture, chooses a direction and continues directly to 6. |
| 6 · Technical design | [Design](references/design.md) and [plan delivery](references/delivery.md) against the approved IDs. |
| 7 · Implementation | Build and test traceable increments. |
| 8 · Testing & review | [Verify the candidate](references/acceptance.md), resolve findings and prepare acceptance checks. |
| 9 · Deployment | [Deploy and verify](references/release.md) the authorized build and target. Record activation separately. |
| 10 · Acceptance | [Obtain actual owner results](references/acceptance.md) on the deployed build. Resolve failures and [evaluate outcomes](references/release.md). |

## Boundaries across every phase

- If no technical option satisfies the approved requirements, show the smallest necessary change and its consequences. Seek approval of a revised SRS only for changed requirements or constraints.
- Respect existing grants without asking twice. Check target, authority, automatic effects, costs and applicable rules before consequential actions. An approved SRS grants no additional spending, publishing, deployment or activation rights. Honor explicit project gates and required reviews. Hold only affected actions.
- Before invoking any optional helper consult [skill selection](references/helpers.md) and inspect the installed instructions. Work directly if unavailable or incompatible. Keep these controls in force for delegates too.
- Scale depth to risk. A small enhancement can use a short SRS and a single project record with links. Keep implementation, merge, deployment, activation, owner acceptance and release distinct.
