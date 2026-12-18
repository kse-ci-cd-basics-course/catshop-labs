"""
Marsik's spaceship shop, now with more than one of it.

Lab 4 ran this somewhere. Lab 5 runs it TWICE, in two environments, from one
image, and the only difference between the two is what the environment handed
it. So this file's job is to make that difference visible:

    /health    nothing            is the process alive
    /ready     THE CONFIGURATION  a hash of what this copy was started with
    /whoami    WHICH COPY         the hostname answering
    /version   WHICH BYTES        the digest this image was deployed as
    /visits    OUR state          a counter, in this environment's own database
    /cats      the shop           the catalogue, with this environment's greeting
    /metrics   OBSERVABILITY      Prometheus counters and latency histogram

Nothing here reads a file to decide how to behave and nothing here knows the
name of a machine. Everything comes from the environment, which is the whole
reason one image can be two environments.
Do not change this file in lab 5. Lab 6 changes it, and that is lab 6.
"""
import hashlib
import json
import logging
import os
import socket
import sys
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path

import flask.cli
from flask import Flask, Response, g, has_request_context, jsonify, request
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest
from werkzeug.exceptions import HTTPException

app = Flask(__name__)

# ── what the environment decides ─────────────────────────────────────────────
# The name of the environment. Deliberately NOT part of the configuration hash
# below: a name is not a configuration. Two environments that differ only by
# their name are one environment wearing two labels, and the hash is what says
# so.
APP_ENV = os.environ.get("APP_ENV", "local")

# Three ordinary settings. These are the kind of thing an environment VARIABLE
# holds: not secret, and different per environment on purpose.
LOG_LEVEL = os.environ.get("LOG_LEVEL", "info")
CAT_GREETING = os.environ.get("CAT_GREETING", "meow")
CATS_PER_PAGE = int(os.environ.get("CATS_PER_PAGE", "3"))

# Two credentials. These are the kind of thing an environment SECRET holds, and
# neither is ever printed: what is printed is a fingerprint, which is enough to
# prove two environments hold different values and useless to anyone who reads
# it.
APP_SECRET = os.environ.get("APP_SECRET", "")
DATABASE_URL = os.environ.get("DATABASE_URL", "")

# Baked in at build time (--build-arg), not set at run time. A version that can
# be changed without rebuilding is not telling you which code is running.
GIT_SHA = os.environ.get("GIT_SHA", "unknown")
# Set by the deployment, because the image cannot know its own digest: the
# digest is of the image, so it exists only after the build finished.
IMAGE_DIGEST = os.environ.get("IMAGE_DIGEST", "unknown")

DB_RETRIES = int(os.environ.get("DB_RETRIES", "30"))
COUNTER_FILE = Path(os.environ.get("COUNTER_FILE", "/tmp/visits.txt"))
INSTANCE_ID = os.environ.get("INSTANCE_ID", socket.gethostname())

CATALOGUE = [
    {"sku": "cat-001", "name": "Marsik", "price": 42.0},
    {"sku": "cat-002", "name": "Sirko", "price": 37.5},
    {"sku": "cat-003", "name": "Barsik", "price": 55.0},
    {"sku": "cat-004", "name": "Murchyk", "price": 29.0},
    {"sku": "cat-005", "name": "Lapka", "price": 61.0},
]

LOG_LEVELS = {
    "debug": 10,
    "info": 20,
    "warning": 30,
    "warn": 30,
    "error": 40,
    "critical": 50,
}
MIN_LOG_LEVEL = LOG_LEVELS.get(LOG_LEVEL.lower(), 20)


def log_json(level, message, **fields):
    """Emit one structured JSON line to stdout with request correlation if active."""
    normalized = level.lower()
    if LOG_LEVELS.get(normalized, 20) < MIN_LOG_LEVEL:
        return
    record = {
        "ts": datetime.now(timezone.utc).isoformat(),
        "level": "warning" if normalized == "warn" else normalized,
        "message": message,
        "env": APP_ENV,
        "instance": INSTANCE_ID,
    }
    if has_request_context() and hasattr(g, "request_id"):
        record["request_id"] = g.request_id
    record.update(fields)
    print(json.dumps(record, separators=(",", ":")), file=sys.stdout, flush=True)


flask.cli.show_server_banner = lambda *args, **kwargs: None


class _JsonLogHandler(logging.Handler):
    def emit(self, record):
        if record.name == "werkzeug" and record.levelno <= logging.INFO:
            return
        log_json(record.levelname.lower(), record.getMessage(), logger=record.name)


for _logger_name in ("werkzeug", "flask.app"):
    _logger = logging.getLogger(_logger_name)
    _logger.handlers = [_JsonLogHandler()]
    _logger.propagate = False

app.logger.handlers = [_JsonLogHandler()]
app.logger.propagate = False


ALLOWED_METHODS = {"GET", "HEAD", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"}

LATENCY_BUCKETS = (0.0005, 0.001, 0.0025, 0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 3.0)

APP_REQUESTS = Counter(
    "app_requests_total",
    "Total HTTP requests handled by the application",
    ["method", "route", "status"],
)
APP_ERRORS = Counter(
    "app_errors_total",
    "Total HTTP 5xx server errors",
    ["method", "route", "status"],
)
APP_REQUEST_SECONDS = Histogram(
    "app_request_seconds",
    "HTTP request duration in seconds",
    ["route"],
    buckets=LATENCY_BUCKETS,
)


def _route_label():
    return request.url_rule.rule if request.url_rule else "unmatched"


def _method_label():
    return request.method if request.method in ALLOWED_METHODS else "OTHER"


@app.before_request
def _start_request():
    rid = (request.headers.get("X-Request-ID") or "").strip()
    if not rid:
        rid = uuid.uuid4().hex
    g.request_id = rid
    g.start_time = time.perf_counter()
    log_json(
        "info",
        "request started",
        method=request.method,
        route=_route_label(),
        path=request.path,
    )


@app.after_request
def _finish_request(response):
    duration = max(0.0, time.perf_counter() - getattr(g, "start_time", time.perf_counter()))
    route = _route_label()
    method = _method_label()
    status = str(response.status_code)

    APP_REQUESTS.labels(method=method, route=route, status=status).inc()
    APP_REQUEST_SECONDS.labels(route=route).observe(duration)
    if response.status_code >= 500:
        APP_ERRORS.labels(method=method, route=route, status=status).inc()

    rid = getattr(g, "request_id", None)
    if rid:
        response.headers["X-Request-ID"] = rid

    level = (
        "error"
        if response.status_code >= 500
        else ("warning" if response.status_code >= 400 else "info")
    )
    log_json(
        level,
        "request completed",
        method=request.method,
        route=route,
        path=request.path,
        status=response.status_code,
        duration_ms=round(duration * 1000, 3),
    )
    return response


@app.errorhandler(HTTPException)
def _handle_http_exception(exc):
    # Preserve 4xx HTTP errors (such as 404 on unknown paths) so they are not turned into 500s.
    return jsonify(error=exc.name, code=exc.code), exc.code


@app.errorhandler(Exception)
def _handle_unexpected_exception(exc):
    log_json("error", "unhandled exception", error=str(exc)[:200])
    return jsonify(error="internal server error"), 500


def fingerprint(value):
    """A value you can compare and cannot read back.

    sha256 of the value, first twelve hex characters, and an empty value is
    reported as empty rather than as the hash of nothing — otherwise every
    environment that forgot the secret would agree with every other one.
    """
    if not value:
        return "unset"
    return hashlib.sha256(value.encode()).hexdigest()[:12]


def config_hash():
    """What this copy was configured with, as one comparable number.

    The point of this function is the SET it hashes. APP_ENV is not in it, and
    neither is anything the machine decided — the hostname, the port, the
    container id. What is in it is exactly what an environment supplied, with
    secrets entering as fingerprints so this can be served to anybody.

    Two environments with the same hash were configured identically, whatever
    their names say.
    """
    material = {
        "log_level": LOG_LEVEL,
        "cat_greeting": CAT_GREETING,
        "cats_per_page": CATS_PER_PAGE,
        "app_secret": fingerprint(APP_SECRET),
        "database": fingerprint(DATABASE_URL),
    }
    blob = json.dumps(material, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(blob.encode()).hexdigest()[:16]


# ── storage ──────────────────────────────────────────────────────────────────
def _db():
    import psycopg

    return psycopg.connect(DATABASE_URL, connect_timeout=3)


def init_db():
    """The database is a separate container and starts at its own pace."""
    for attempt in range(1, DB_RETRIES + 1):
        try:
            with _db() as conn:
                conn.execute(
                    "CREATE TABLE IF NOT EXISTS visits ("
                    "  id serial PRIMARY KEY, at timestamptz DEFAULT now())"
                )
            log_json("info", "db ready", attempt=attempt)
            return True
        except Exception as exc:  # noqa: BLE001 — any driver error means "not yet"
            log_json(
                "warning",
                "db not ready",
                attempt=attempt,
                retries=DB_RETRIES,
                error=str(exc)[:200],
            )
            time.sleep(1)
    log_json("error", "giving up on the database — /visits will answer 503")
    return False


def bump_db():
    with _db() as conn:
        conn.execute("INSERT INTO visits DEFAULT VALUES")
        return conn.execute("SELECT count(*) FROM visits").fetchone()[0]


def bump_file():
    COUNTER_FILE.parent.mkdir(parents=True, exist_ok=True)
    n = int(COUNTER_FILE.read_text().strip() or 0) if COUNTER_FILE.exists() else 0
    n += 1
    COUNTER_FILE.write_text(str(n))
    return n


# ── routes ───────────────────────────────────────────────────────────────────
@app.get("/health")
def health():
    """Liveness. Says nothing about the database, on purpose."""
    return "ok\n"


@app.get("/ready")
def ready():
    """Readiness, and the evidence that this environment is its own environment.

    `config` is the hash; `secret` and `database` are fingerprints. Nothing here
    is a secret, and all of it is comparable between two running copies.
    """
    body = {
        "env": APP_ENV,
        "config": config_hash(),
        "greeting": CAT_GREETING,
        "log_level": LOG_LEVEL,
        "cats_per_page": CATS_PER_PAGE,
        "secret": fingerprint(APP_SECRET),
        "database": fingerprint(DATABASE_URL),
        "store": "postgres" if DATABASE_URL else "file",
    }
    try:
        if DATABASE_URL:
            with _db() as conn:
                conn.execute("SELECT 1")
        return jsonify(ready=True, **body)
    except Exception as exc:  # noqa: BLE001
        log_json("error", "readiness check failed", error=str(exc)[:200])
        return jsonify(ready=False, error=str(exc)[:200], **body), 503


@app.get("/whoami")
def whoami():
    """Which copy answered. With one replica this is noise; with two it is the lesson."""
    return jsonify(
        host=socket.gethostname(),
        env=APP_ENV,
        instance=INSTANCE_ID,
        forwarded_for=request.headers.get("X-Forwarded-For"),
        request_id=getattr(g, "request_id", None) or request.headers.get("X-Request-ID"),
    )


@app.get("/version")
def version():
    """Which bytes are running. The promotion check reads this."""
    return jsonify(sha=GIT_SHA, digest=IMAGE_DIGEST, env=APP_ENV)


@app.get("/visits")
def visits():
    """This environment's own state, in this environment's own database."""
    try:
        n = bump_db() if DATABASE_URL else bump_file()
        log_json("info", "visit recorded", visits=n, store="postgres" if DATABASE_URL else "file")
        return jsonify(visits=n, store="postgres" if DATABASE_URL else "file", env=APP_ENV)
    except Exception as exc:  # noqa: BLE001
        log_json("error", "visit update failed", error=str(exc)[:200])
        return jsonify(error=str(exc)[:200], store="postgres" if DATABASE_URL else "file"), 503


@app.get("/cats")
def cats():
    """The shop. Paged by a number the environment chose."""
    page = max(1, int(request.args.get("page", "1")))
    start = (page - 1) * CATS_PER_PAGE
    items = CATALOGUE[start : start + CATS_PER_PAGE]
    log_json("info", "catalogue page served", page=page, returned=len(items))
    return jsonify(
        greeting=CAT_GREETING,
        env=APP_ENV,
        page=page,
        per_page=CATS_PER_PAGE,
        total=len(CATALOGUE),
        cats=items,
    )


@app.get("/metrics")
def metrics():
    """Expose Prometheus metrics for this process."""
    return Response(generate_latest(), content_type=CONTENT_TYPE_LATEST)


if __name__ == "__main__":
    if DATABASE_URL:
        init_db()
    port = int(os.environ.get("PORT", "8080"))
    log_json(
        "info",
        "catshop starting",
        port=port,
        config=config_hash(),
        store="postgres" if DATABASE_URL else str(COUNTER_FILE),
    )
    # Threaded, single process. One process is why a counter in memory is a
    # counter, which matters the moment lab 6 adds one.
    app.run(host="0.0.0.0", port=port, threaded=True)
