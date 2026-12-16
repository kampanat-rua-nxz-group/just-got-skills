# Flaky fix playbook

**You own the root cause. A retry or a longer timeout is not a fix.**

1. Run Start from [SKILL.md](SKILL.md), with a `fix` branch.
2. Reproduce: `npx playwright test <spec> -g "<title>" --repeat-each=20 --retries=0`. Record the `failures F of 20` line that `run.py` prints. With no failure, run the folder with the CI worker count. With still no failure, report both counts and stop: a fix without a failing run is a guess.
3. Open the trace of a failing run. Classify the cause: a missing web-first wait, shared test data, the environment, or a product bug.
4. For a product bug, invoke `defect`. For an environment cause, report it with the trace path. In both cases leave the test as it is and go to the reply.
5. Fix the one cause the trace shows. Replace the guess with a condition: a web-first assertion, test data the test owns, or setup that waits for readiness.
6. Run the step 2 command again. It must show 0 failures out of 20; any failure sends you back to step 3. Paste the before and after summaries.
7. Run Finish from SKILL.md. The commit subject is `fix(flaky): <cause>`, with both failure counts in the body.

**Reply:** the failure rate before and after with the command, the cause with the trace path, the fix, the commit message, and every `skip:` line.
