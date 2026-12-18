# Lab 6 — PromQL Queries

All queries filter by `student="alienmasterr"` and aggregate across both `copy` instances (`0` and `1`) using `sum by (...)` so per-process counters are not read twice as independent series.

## 1. Error rate by environment

Rate of HTTP 5xx responses per second in each environment (`integration` vs `prod`):

```promql
sum by (env) (rate(app_errors_total{student="alienmasterr"}[5m]))
```

As a proportion of total requests (SLO error ratio):

```promql
sum by (env) (rate(app_errors_total{student="alienmasterr"}[5m]))
  / sum by (env) (rate(app_requests_total{student="alienmasterr"}[5m]))
```

**Observed answer (`https://grizik.tech/obs/api/v1/query`):**
- `integration`: `0` req/s (right after the first intentional `500` on `/cats?page=bad`, the new series appeared with 1 sample so `rate()` was `0` until the next scrape; `prod` had no 5xx series / `0` errors).

---

## 2. p95 latency by environment

95th percentile request latency (in seconds) across all routes, aggregated over `copy` and `route` before computing the quantile:

```promql
histogram_quantile(
  0.95,
  sum by (le, env) (rate(app_request_seconds_bucket{student="alienmasterr"}[5m]))
)
```

**Observed answer (`https://grizik.tech/obs/api/v1/query`):**
- `integration`: `0.02275` s (~22.8 ms; peaked at `0.075` s / 75 ms under DB-backed `/visits` traffic)
- `prod`: `0.0023875` s (~2.39 ms)

---

## 3. Question where `integration` and `prod` answer differently

**Question:** How does request rate by route differ between `integration` and `prod`?

```promql
sum by (env, route) (rate(app_requests_total{student="alienmasterr"}[5m]))
```

**Observed answer (`https://grizik.tech/obs/api/v1/query`):**
- `integration`: `/cats` = `0.00417` req/s, `/visits` = `0.00417` req/s, `/metrics` = `0.06667` req/s, `/health` = `0`, `/ready` = `0`, `/whoami` = `0`
- `prod`: `/metrics` = `0.06667` req/s, `/health` = `0`, `/ready` = `0`, `/whoami` = `0` (no `/cats` or `/visits` traffic)

`integration` carries application traffic to `/cats` and `/visits` (plus the intentional `/cats?page=bad` 500 check), whereas `prod` only reflects periodic platform scrapes (`0.06667` req/s = 2 copies × 1 scrape / 30s) and initial deployment checks.
