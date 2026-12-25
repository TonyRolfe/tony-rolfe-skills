# Verification and user acceptance

## 8 · Testing & review

Derive checks from approved criteria, changed behavior and risks. Identify the build, test data, environment and expected result before running each check. Record observed results with [evidence](../assets/evidence.md) or link the project's existing reports. Keep failed, skipped, blocked and unperformed checks visible.

- Cover normal journeys, negative cases, regressions and boundaries. Select appropriate unit, integration and end-to-end tests. Assess security and privacy, performance, accessibility, supported browsers and devices, failure and recovery, data integrity and operational readiness. Explain material gaps.
- For user-facing changes, actually operate the relevant interface and inspect rendered results. Check navigation, input, success, failure, empty states and applicable display sizes with realistic data. Capture sanitized evidence. A route, screenshot alone, DOM assertion or green test suite cannot establish a usable journey.
- Seek independent review when warranted and authorized against the actual diff, requirements and repository standards. Verify findings, remediate and recheck fixes on the final revision. Track unresolved risks and any required reviews still missing. A self-check cannot satisfy an independent review requirement.

Build one walkthrough per approved journey with IDs, prerequisites, safe sample inputs, steps, expected observable results, cleanup and owner-only judgments. Rehearse safely, then proceed to [deployment](release.md) for authorized full delivery.

## 10 · Acceptance after deployment

Verify deployment evidence for the exact build and environment. Confirm the deployed candidate is accessible to the intended role in the intended environment. Check health, permissions, dependencies, flags and data. Exercise each journey there independently, within authority. If a prerequisite is missing, report and repair it before inviting the owner. Keep any unavoidable owner-only setup separate from the invitation.

When ready, present the shortest usable walkthrough and decision requested. Record who accepted or rejected which criteria, when, for which build and environment, with a decision reference. Silence, an agent's successful rehearsal and a merged PR leave acceptance pending.

For rejection, preserve the original result, reproduce the defect, mark affected IDs and release gates blocked, repair within scope, rerun affected and regression checks, review and redeploy the fix within authority, then obtain fresh owner results on the verified deployment. For new scope use [change control](project-state.md). Retain earlier acceptance only for demonstrably unaffected behavior. When acceptance criteria are met, [close out](release.md).
