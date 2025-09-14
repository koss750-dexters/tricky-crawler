#!/usr/bin/env python3

import os
import json
import argparse
from datetime import datetime
from flask import Flask, request, jsonify, send_from_directory

BASE_DIR = "/var/www"
QUEUE_FILE = os.path.join(BASE_DIR, "visit_queue.json")
STATE_FILE = os.path.join(BASE_DIR, "visit_state.json")
LOG_DIR = os.path.join(BASE_DIR, "site_logs")
STATIC_DIR = os.path.join(BASE_DIR, "static")
PROOF_DIR = os.path.join(BASE_DIR, "proof")

app = Flask(__name__, static_folder=STATIC_DIR, static_url_path="/static")


def load_json(path, default):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default


def save_json(path, data):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(tmp, path)


def cors(resp):
    resp.headers["Access-Control-Allow-Origin"] = "*"
    resp.headers["Access-Control-Allow-Headers"] = "Content-Type"
    resp.headers["Access-Control-Allow-Methods"] = "GET,POST,DELETE,OPTIONS"
    return resp


@app.after_request
def add_cors_headers(response):
    return cors(response)


@app.route("/", methods=["GET"])
def index():
    return send_from_directory(STATIC_DIR, "index.html")


@app.route("/api/queue", methods=["GET"])
def get_queue():
    data = load_json(QUEUE_FILE, {"items": []})
    return jsonify(data)


@app.route("/api/queue", methods=["POST", "OPTIONS"])
def upsert_queue_item():
    if request.method == "OPTIONS":
        return cors(app.response_class(status=204))
    payload = request.get_json(force=True, silent=True) or {}
    url = (payload.get("url") or "").strip()
    if not url:
        return jsonify({"error": "url required"}), 400
    frequency = int(payload.get("frequency") or 1)
    use_proxy = bool(payload.get("use_proxy"))
    search_term = payload.get("search_term")
    q = load_json(QUEUE_FILE, {"items": []})
    # upsert by url
    updated = False
    for item in q.get("items", []):
        if item.get("url") == url:
            item.update({"frequency": frequency, "use_proxy": use_proxy, "search_term": search_term})
            updated = True
            break
    if not updated:
        q.setdefault("items", []).append({
            "url": url,
            "frequency": frequency,
            "use_proxy": use_proxy,
            "search_term": search_term
        })
    save_json(QUEUE_FILE, q)
    return jsonify({"ok": True, "updated": updated})


@app.route("/api/queue", methods=["DELETE", "OPTIONS"])
def delete_queue_item():
    if request.method == "OPTIONS":
        return cors(app.response_class(status=204))
    url = (request.args.get("url") or "").strip()
    if not url:
        return jsonify({"error": "url required"}), 400
    q = load_json(QUEUE_FILE, {"items": []})
    before = len(q.get("items", []))
    q["items"] = [it for it in q.get("items", []) if it.get("url") != url]
    save_json(QUEUE_FILE, q)
    return jsonify({"ok": True, "removed": before - len(q.get("items", []))})


@app.route("/api/recompute", methods=["POST", "OPTIONS"])
def recompute_schedule():
    if request.method == "OPTIONS":
        return cors(app.response_class(status=204))
    state = load_json(STATE_FILE, {})
    # Clear the stored day to force recompute within 60s by scheduler
    state.pop("day", None)
    save_json(STATE_FILE, state)
    return jsonify({"ok": True})


def list_log_files():
    os.makedirs(LOG_DIR, exist_ok=True)
    items = []
    for name in os.listdir(LOG_DIR):
        if not name.startswith("@"):  # site files are prefixed with @
            continue
        if not name.endswith(".txt"):
            continue
        p = os.path.join(LOG_DIR, name)
        try:
            st = os.stat(p)
            items.append({
                "domain": name[1:-4],
                "file": name,
                "size": st.st_size,
                "mtime": int(st.st_mtime)
            })
        except Exception:
            continue
    items.sort(key=lambda x: x["mtime"], reverse=True)
    return items


@app.route("/api/logs/domains", methods=["GET"])
def logs_domains():
    return jsonify({"domains": list_log_files()})


def tail_file(path: str, n: int):
    try:
        with open(path, "rb") as f:
            f.seek(0, os.SEEK_END)
            end = f.tell()
            size = end
            block = 1024
            data = b""
            while size > 0 and data.count(b"\n") <= n:
                seek = max(0, size - block)
                f.seek(seek)
                data = f.read(end - seek) + data
                end = seek
                size = seek
            lines = data.splitlines()[-n:]
            return [ln.decode("utf-8", errors="replace") for ln in lines]
    except Exception:
        return []


@app.route("/api/logs", methods=["GET"])
def get_logs():
    domain = (request.args.get("domain") or "").strip()
    limit = int(request.args.get("limit") or 200)
    contains = (request.args.get("contains") or "").strip()
    if not domain:
        return jsonify({"error": "domain required"}), 400
    path = os.path.join(LOG_DIR, f"@{domain}.txt")
    lines = tail_file(path, limit)
    if contains:
        lines = [ln for ln in lines if contains in ln]
    return jsonify({"domain": domain, "lines": lines})


@app.route("/proof/<path:filename>", methods=["GET"])
def serve_proof(filename):
    # Serve screenshots under /dashboard/proof/... via Apache proxy
    safe_path = os.path.normpath(filename)
    # Prevent .. traversal
    if safe_path.startswith(".."):
        return jsonify({"error": "invalid path"}), 400
    return send_from_directory(PROOF_DIR, safe_path)


@app.route("/api/health/summary", methods=["GET"])
def get_health_summary():
    import subprocess
    try:
        # Generate fresh health report
        subprocess.run(["/usr/bin/python3", "/var/www/health_monitor.py"], 
                      cwd="/var/www", timeout=30, check=True)
        
        health_data = load_json("/var/www/health_data.json", {})
        return jsonify(health_data.get('summary', {}))
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/health/domain/<domain>", methods=["GET"])
def get_domain_health(domain):
    try:
        health_data = load_json("/var/www/health_data.json", {})
        domain_data = health_data.get('domains', {}).get(domain, {})
        return jsonify(domain_data)
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/health/proxies", methods=["GET"])
def get_proxy_health():
    try:
        health_data = load_json("/var/www/health_data.json", {})
        return jsonify(health_data.get('proxies', {}))
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/health/full", methods=["GET"])
def get_full_health():
    import subprocess
    try:
        # Generate fresh health report
        subprocess.run(["/usr/bin/python3", "/var/www/health_monitor.py"], 
                      cwd="/var/www", timeout=30, check=True)
        
        health_data = load_json("/var/www/health_data.json", {})
        return jsonify(health_data)
    except Exception as e:
        return jsonify({"error": str(e)}), 500


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", default="0.0.0.0")
    parser.add_argument("--port", type=int, default=8787)
    args = parser.parse_args()
    os.makedirs(STATIC_DIR, exist_ok=True)
    os.makedirs(LOG_DIR, exist_ok=True)
    app.run(host=args.host, port=args.port)


if __name__ == "__main__":
    main()


