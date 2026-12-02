# Concurrency

| Run | What | URL |
|---|---|---|
| A | cancelled | https://github.com/alienmasterr/catshop-labs/actions/runs/46972090222 |
| B | completed, superseded A | https://github.com/alienmasterr/catshop-labs/actions/runs/46972189802 |

**Group:** `ci-${{ github.ref }}` — one queue per ref, so a push to `lab-03` never cancels `main`.

**What was cancelled:** run A, pushed from `lab-03`, while it was in the `<test/build/qa>` job
(fill in from the run page: which job was running when it was cancelled).

**Why that was safe:** nothing irreversible had happened yet. `publish` only runs after `qa` is
green, and it had not started, so `published.txt` was not touched. If a build had already pushed
an image, it is tagged by commit sha and addressed by digest, so an orphaned image does not change
what anyone pulls. Run B starts from a newer commit and writes its own digest.

**Why `cancel-in-progress` is not a bare `true`:** on `main` it is `false`, so a run that is
publishing is never cut off halfway. The `publish` job also has its own group with
`cancel-in-progress: false`, so two publishes queue instead of racing on `git push`.