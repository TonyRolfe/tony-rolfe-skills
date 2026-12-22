# Feasibility and design

## 4 · Compare alternatives against the approved SRS

For each material choice identify the deciding requirement IDs and guardrails. Inspect existing infrastructure, reusable components and prior decisions. Compare plausible alternatives including reuse, buy, build or leaving the current process in place. Reject options that violate hard constraints before ranking the rest.

Use primary sources with links and dates for changeable facts. Compare feasibility, accuracy, latency, scalability, security, privacy, licensing, maintainability, operational complexity and vendor dependence. Estimate setup and ongoing costs with units, volume, limits and uncertainty. Label observed facts, measurements, estimates and assumptions separately.

If an experiment could change the recommendation, define the question, decision threshold and representative fixture first. Use authorized, isolated disposable resources with synthetic data. Record method, results and limitations. Keep prototype code out of production. Never incur a charge to resolve a budget question without authority.

Recommend one option, explain trade-offs and remaining uncertainty, and identify conditions that would reverse it. If rejected, record why and reevaluate viable alternatives. If none fit, return the smallest necessary scope or budget decision to the owner. A research-only request stops with findings.

## 5 · Design the solution

Map the chosen option to requirements. Describe applicable system boundaries, component responsibilities, domain language, data model and persistence, contracts and integrations, navigation and user experience, authorization and privacy, error handling and recovery, observability, deployment and support, cost limits, backups, migration and rollback.

For each significant decision follow the project's ADR convention or record status, context and IDs, alternatives, evidence, decision, consequences and reversal conditions. Preserve superseded decisions. Make routine choices independently. Before committing to a consequential choice obtain the relevant owner decision. Advance when the design covers MVP constraints, risks have defensible treatments and no unresolved decision blocks the proposed work.
