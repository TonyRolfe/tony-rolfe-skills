# From approved requirements to technical design

## 4 · Assess architectural impact

Compare the approved IDs with the current implementation, contracts, tests and prior decisions. Record **yes** or **no**, affected IDs and the evidence behind the decision. The agent makes this call.

- **Yes → review.** Examples include establishing a new persistent data model, changing who owns shared state, crossing domains, changing a shared contract, introducing a trust or integration dependency, or substantially expanding an existing workflow. For a new system, review its foundational choices.
- **No → technical design.** Skip the review when existing responsibilities and contracts fit, such as a local presentation change or a fix within an established module. A one-line rationale suffices.

If evidence is unclear, inspect the affected paths and review any material uncertainty. Recheck impact when the scope or underlying assumptions change. Reuse a prior decision while its evidence still holds.

## 5 · Review the affected architecture when impact is present

Read the relevant glossary and architecture decision records (ADRs) if available. Trace a representative journey through the affected modules and tests. Identify who owns each rule and write, what callers must know, and where a failure could spread. Distinguish observed friction from risks introduced by the proposal.

Compare viable approaches, including extending the existing design. Check which option keeps a change local, gives callers a simpler interface, and lets tests verify behavior through that interface. Consider data integrity, compatibility, migration and recovery. For a new system, walk through an expected change or failure against the proposed alternatives.

Choose the approach that best meets the approved IDs. Record the evidence, alternatives, trade-offs, risks, mitigations and reversal conditions in project state or an ADR. Explain any departure from an existing decision and preserve its history. Keep unrelated cleanup out of scope. **Continue to technical design immediately.** Do not wait for the owner to choose a candidate or approve the review. See [helper compatibility](helpers.md) for optional tooling.

## 6 · Design the solution

For either path, check feasibility in proportion to risk. Reuse review findings. Verify material assumptions about accuracy, latency, scalability, security, privacy, licensing, maintainability, operational complexity, vendor dependence and cost. Use dated primary sources for changeable facts. Separate measurements, estimates and assumptions.

If an experiment could change the choice, define the question, threshold and representative fixture first. Use authorized, isolated disposable resources with synthetic data. Record method, results and limitations. Keep prototype code out of production. Never incur a charge to resolve a budget question without authority.

Map the chosen approach to requirements. Specify relevant responsibilities, domain language, data and interfaces, user journeys, error handling, observability, migration, deployment, backup and rollback. Select alternatives independently within the approved constraints. If none fit, use [change control](project-state.md). Advance to the [technical specification and delivery plan](delivery.md) when risks have defensible treatments.
