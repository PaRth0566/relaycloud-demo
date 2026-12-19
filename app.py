"""Small demo app. The same code runs in a container, on Kubernetes and on AWS Lambda."""
from html import escape
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from urllib.parse import unquote, urlsplit


def count_visit():
    """Save one visit in PostgreSQL and return the total, or None when no database is configured."""
    address = os.environ.get("DATABASE_URL")
    if not address:
        return None
    import pg8000.native

    url = urlsplit(address)
    db = pg8000.native.Connection(unquote(url.username), password=unquote(url.password or ""), host=url.hostname,
                                  port=url.port or 5432, database=url.path[1:], timeout=5)
    try:
        db.run("CREATE TABLE IF NOT EXISTS visits (id bigserial PRIMARY KEY, at timestamptz NOT NULL DEFAULT now())")
        db.run("INSERT INTO visits DEFAULT VALUES")
        return db.run("SELECT count(*) FROM visits")[0][0]
    finally:
        db.close()


def platform():
    if os.environ.get("AWS_LAMBDA_FUNCTION_NAME"):
        return "AWS Lambda"
    return "Kubernetes" if os.path.isdir("/var/run/secrets/kubernetes.io") or os.environ.get("KUBERNETES_SERVICE_HOST") \
        else "Docker container"


def respond(path):
    """Return the status, content type and body for a path."""
    if path == "/health":
        return 200, "application/json", json.dumps({"status": "ok"})
    if path not in ("/", "/api"):
        return 404, "application/json", json.dumps({"error": "not found"})
    try:
        visits = count_visit()
    except Exception as error:
        print("database error:", type(error).__name__, flush=True)
        return 503, "application/json", json.dumps({"error": "database unavailable"})
    facts = {"platform": platform(), "revision": os.environ.get("RELEASE_SHA", "local")[:10],
             "message": os.environ.get("MESSAGE", "Hello from RelayCloud"),
             "database": "not used" if visits is None else "connected", "visits": visits}
    if path == "/api":
        return 200, "application/json", json.dumps(facts)
    rows = "".join(f"<dt>{name}</dt><dd>{escape(str(facts[name]))}</dd>"
                   for name in ("platform", "revision", "database", "visits") if facts[name] is not None)
    return 200, "text/html; charset=utf-8", f"""<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>RelayCloud demo</title>
<style>body{{font:16px system-ui;max-width:32rem;margin:15vh auto;padding:0 1rem}}
dl{{display:grid;grid-template-columns:8rem 1fr;gap:.5rem}}dt{{color:#666}}dd{{margin:0}}</style>
<h1>{escape(facts["message"])}</h1><dl>{rows}</dl></html>"""


def handler(event, context):
    """AWS Lambda entry point for a function URL."""
    status, kind, body = respond(event.get("rawPath") or "/")
    return {"statusCode": status, "headers": {"content-type": kind}, "body": body}


class Server(BaseHTTPRequestHandler):
    def do_GET(self):
        status, kind, body = respond(urlsplit(self.path).path)
        data = body.encode()
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", int(os.environ.get("PORT", "8080"))), Server).serve_forever()
