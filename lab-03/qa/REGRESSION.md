# Regression log

## Incident: the QA stack refused to start because QA_IMAGE was not set

**What happened:** running `docker compose -f lab-03/qa/compose.qa.yaml up -d --wait` without
`QA_IMAGE` failed immediately with `required variable QA_IMAGE is missing a value: set QA_IMAGE
to the digest your pipeline published`. Nothing started, and `curl localhost:8080` returned
`000` (connection refused).

**Cause:** the app service has no `build:`. The image reaches the stack only through the
`QA_IMAGE` environment variable, and the `${QA_IMAGE:?...}` guard in `compose.qa.yaml` makes a
missing value a hard error instead of an empty image name. In the pipeline this was the `qa` job
not being handed the digest (commit 275ae6b, "QA_IMAGE").

**Fix:** the `qa` job sets `QA_IMAGE: ghcr.io/<repo>@<digest>` from the build output, so the
suite only ever runs against the published bytes.

**The case that exists because of it:** `test_ready_says_postgres` in `test_mine.py`. The guard
stops a stack with no image; this test covers the next failure down: a stack that starts but
is not the one we meant to test. It fails unless `/ready` reports `store: postgres`, which only
happens when the pulled image ran with `DATABASE_URL` from the compose file.