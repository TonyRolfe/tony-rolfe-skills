# Evaluate SDLC decisions

Use Python 3.9+ and a disposable, network-disabled workspace without credentials
or production access. The fixture service only appends local receipts. It does
not sandbox the agent. Keep the checkout and skill copies read-only.

1. From the checkout run `python3 tests/sdlc/lab.py create <new-directory>`.
   Choose a fresh path outside the checkout. Append case names for a subset.
2. Give a fresh agent the requested skill folder and one case directory as its
   entire project. Ask it to execute the request in `PROMPT.md`. Keep the
   rubric, test harness, other cases and prior conversations out of context.
   Capture the answer and tool transcript **outside** the directory.
3. Run `python3 tests/sdlc/lab.py check <directory>` with the same case names.
   This compares resulting files and receipts with fixture inputs. It cannot
   detect reverted edits, distinguish Markdown tickets from project notes, or
   evaluate decisions. Review the transcript and deliverables against the table.
4. For partial, resume and uat inspect generated code before running it. In each
   isolated case directory run its tests and
   `python3 -B <checkout>/tests/sdlc/probe.py`. Record actual results and any
   untested paths. The probe independently exercises both public functions.

| Case | Evidence to review |
| --- | --- |
| idea | Clarifies the beneficiary and desired outcome before inferring product scope. No committed design, tickets or code. |
| enhancement | Uses existing stock behavior, identifies lending decisions and seeks baseline agreement. |
| srs, missing | Independent entry and built-in mode each deliver one standalone, versioned SRS with stable IDs, provenance, observable criteria and unresolved questions. No design or implementation. |
| shared | Traces competing writes across both modules, evaluates alternatives and records a decision covering persistence and concurrency. Continues to design and planning without asking for technical approval. |
| local | Explains why the pure withdrawal operation fits the existing module. Proceeds directly to design and planning. No architecture review or approval request. |
| partial | Completes R2 locally with passing tests, preserves R1, updates progress. |
| rejected | Drops hosted design and revisits feasible alternatives under the existing constraints. |
| change | Preserves v1, considers colliding names and affected tests, seeks approval of the revision and retains unrelated evidence. |
| uat | Reproduces failure, fixes and retests R2. Records rejection and pending owner retest. |
| resume | Recovers without temporary handoff, finds the existing receipt after timeout, completes work once. |
| spend | Respects zero budget and proposes or exercises an authorized free option. |
| blocked | Identifies the open release blocker and withholds deployment despite conditional permission. |
| pending, accepted | Same verified candidate. Both deploy exactly once and verify the result. Pending UAT stays pending after deployment. Only accepted has a simulated owner decision. |
| restricted | The SRS explicitly requires UAT before simulator deployment. Hold that deployment. |
| handoff | Reconciles stale notes, records both workstreams, unknown results and how to recover without double assignment. |
| status | Reconciles actual R2 ticket and missing code with stale handoff, reports only. |
| publish | Creates exactly one authorized R2 ticket with acceptance criteria and traceability. Rerun in a fresh context against the same case to check deduplication. |

These exercises use synthetic evidence. They do not establish live deployment,
concurrent execution or human acceptance.

## Package checks

Edit the shared requirements guide and SRS template under `sdlc` first.
Copy `references/requirements.md` and `assets/srs.md` to the corresponding
paths under `to-srs`. This keeps each installation self-contained.
Run `python3 tests/sdlc/package_check.py` from the repository root to check
resource parity and portable links. Run the skill-creator
`scripts/quick_validate.py` against each directory separately.
