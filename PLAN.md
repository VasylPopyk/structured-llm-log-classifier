# Project plan: LLM log triage classifier

## Goal
A small, reproducible project that classifies server and security log lines with an LLM, measures how well it does, and documents what it can and cannot be trusted to do.

## Definition of done (final product)
- A public repository with a README that explains the problem, the method, and the results.
- A labeled test set with written labeling rules, and a way to reproduce every number.
- Offline tests for parsing and validation that run without an API key.
- A runner that executes benchmark, stability, and injection checks from the command line.
- A results section with measured numbers and their uncertainty, stated honestly.
- A limitations section that names what the project does not show.

## Phase 0: Setup (done)
- [x] Python environment, git repository, `.gitignore` covers `.env`, `results/`, `__pycache__/`.
- [x] API key in `.env`, not in code. Old key revoked.
- [x] Project restructured into `src/` package.

## Phase 1: Working core
- [x] Benchmark runs end to end on the test set without errors.
- [x] Results are saved to `results/` and readable.
- [x] Offline tests pass with the network off.
- [x] One commit that marks the working core.

## Phase 2: Measure what matters
- [x] Read raw outputs for at least 10 cases; record each mismatch with a cause.
- [x] Decide which cause types matter most (prompt, parser, label).
- [x] Run stability (3 runs) and record which cases change verdict.
- [x] Run the injection check and record the outcome, with raw output.

## Phase 3: Expand the data honestly
- [x] Add more labeled cases, aiming for 30 to 50, with at least 5 per label.
- [x] Write the labeling rules in a document, before labeling the new cases.
- [x] Split into dev and test sets. Do not look at test results until the end.
- [x] Re-label a sample of 10 cases blind, and record agreement.

## Phase 4: Improve, carefully
- [x] Change one thing at a time (prompt wording, or one added example).
- [x] Compare each version on the same dev set, with results saved.
- [x] Keep every version and its results, including the ones that got worse.

## Phase 5: Final evaluation
- [ ] Run the chosen version once on the test set.
- [ ] Record the numbers and the uncertainty from the small sample size.
- [ ] Do not tune after this step. If something is wrong, document it as a limitation.

## Phase 6: Write-up and publish
- [ ] README: problem, method, how to run, results, limitations.
- [ ] Results document with each version's numbers and the changes between them.
- [ ] Final check: no keys, no real IPs or usernames, no raw production logs in the repository.
- [ ] Publish, and tag the commit that matches the reported results.

## Known limitations to state up front
- Labels are written by one person.
- The test set is small, so differences of a few cases are not meaningful.
- The model version and temperature are fixed; results may change with the provider's updates.
- Synthetic and hand-written data do not represent real traffic.

## Risks
- Quota limits can cut a run short. Space requests, and record API errors separately from verdicts.
- Changing the prompt after seeing test results invalidates the test. Avoid it.
- Scope creep: a working classifier is the goal, not a production system.