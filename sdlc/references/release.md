# Deployment and follow-up

## 9 · Deploy and verify

Compare the exact candidate with the approved deployment criteria. Use the [evidence template](../assets/evidence.md) or existing record. Reconcile every MVP ID, applicable checks and reviews, security, operational readiness, known limitations and outstanding defects. Verify that fixes did not invalidate earlier evidence. Check target, ref, rollout authority, automatic effects and cost limits.

Hold deployment for a blocking defect, missing mandatory pre-deployment evidence, unmet project restriction or insufficient authority. List affected IDs, evidence gaps and remedies. Resolve authorized blockers when execution is in scope. A readiness assessment ends with the verdict.

Pending final owner acceptance is expected. Proceed with authorized deployment unless an explicit project rule requires earlier acceptance for that target. Honor any such rule and verify the resulting deployment before closing acceptance. Keep deployment readiness separate from final release criteria.

Before rollout document release notes, prerequisites, migration order, backups and restore verification, rollback trigger and procedure, monitoring and post-deployment checks. Identify irreversible steps and confirm authority before crossing them. Use established deployment workflows and reconcile [external operations](project-state.md). Track the run and verify the deployed version, health, data integrity and critical journeys. Verify activation separately. If checks fail, stop rollout and follow authorized recovery procedures. Record actual outcomes and unresolved impact. On success proceed to [acceptance](acceptance.md) for this build and environment.

## Close out after acceptance

Declare release only when applicable rollout and acceptance criteria are met. Recheck the deployed system and available operational evidence over the agreed window. Compare each objective with its baseline and target. Distinguish observed results, estimates and unavailable or immature measures. Record an owner and follow-up point for unfinished measurement. Capture lessons, deferred improvements and technical debt without silently expanding scope. Deliver a concise handoff with links to the version, accepted requirements, operating and recovery instructions, limitations, unresolved work and next decisions.
