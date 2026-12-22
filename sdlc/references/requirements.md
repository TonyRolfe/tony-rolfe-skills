# Discovery, SRS and baseline

## 1 · Find the smallest useful outcome

Inspect the environment, existing flows, prior decisions, reported failures and available evidence within scope. For an enhancement identify the current journey and behavior that must survive. State the problem, beneficiaries, baseline, desired change, stakeholders, constraints, assumptions and risks in a short brief. Challenge expensive assumptions with a simpler complete journey. Separate facts you can check from decisions only the owner can make. Group independent owner questions and recommend an answer to each.

## 2 · Write the standalone SRS

Use the [SRS template](../assets/srs.md) or an equivalent project format. Include enough context to read it without chat history. Keep a small effort concise. Mark irrelevant areas with a reason. Write observable behavior and quality thresholds. Include failure, misuse and recovery cases. Record a mandated technology only with the owner's direction or verified constraint that requires it. Leave architecture, implementation decisions and ticket creation for later.

Give each objective and requirement a permanent ID. For every requirement record its origin and evidence separately from priority, approval and assumptions. Label suggested values as proposals. Describe a check someone could perform with a concrete starting state, action and observable result. Flag unverifiable language, contradictions and uncovered journeys. Preserve stable IDs across revisions. Retire obsolete IDs without recycling.

**SRS-only mode** — keep the brief inside the document. Deliver only the requested SRS, locally in the project's documentation area or in the response if files are out of scope. For revisions preserve approved text, identify the previous version, summarize impacts and mark changed requirements pending review. No state scaffolding, tracker writes, publication, design, code or deployment. Stop here.

## 3 · Review with the owner

Show material ambiguities, conflicts and the cost of deferring decisions. Recommend priorities using value, risk and dependencies. Propose the smallest complete end-to-end outcome, including necessary operational and quality requirements. Show included IDs, deferred enhancements, explicit exclusions, measurable success targets, UAT conditions and release blockers. Check every MVP journey against the IDs in both directions.

Obtain explicit owner approval tied to this version and scope. Record the decision, source and date with the baseline. If approval is absent, material questions remain or the owner requests changes, keep a draft and return the concrete decisions needed. Technical feasibility work that selects a solution waits for this gate.
