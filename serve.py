#!/usr/bin/env python3
"""Lonely-host-style PC companion for ps5-discord-ng (stdlib only, no deps).

Serves a web UI on http://0.0.0.0:8000 and exposes a small JSON API that talks
directly to the PS5 homebrew services:
  :9021 elfldr (payload send)   :2121 ftpsrv (files)   :8099 on-console setup

Endpoints:
  GET  /                     -> web UI
  GET  /api/probe?host=IP    -> reachability of :9021 / :2121
  POST /api/send-payload     -> {host} send out/ps5-discord-ng.elf to :9021
  GET  /api/status?host=IP   -> fetch /data/discord_ng/discord_ng.log + state.txt
  POST /api/set-token        -> {host, token, type} upload token.txt/mode.txt,
                                then send payload (hot token update, no reboot)
  POST /api/reauth           -> create /data/discord_ng/reauth via FTP,
                                then send payload (re-opens :8099 setup)
"""
import ftplib
import io
import json
import pathlib
import socket
import http.server

ROOT = pathlib.Path(__file__).resolve().parent
ELF_PATH = ROOT / "out" / "ps5-discord-ng.elf"
WEB_DIR = ROOT / "web"

FTP_PORT = 2121
ELF_PORT = 9021
DATA_DIR = "/data/discord_ng"


def tcp_probe(host, port, timeout=3.0):
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


def ftp_connect(host):
    ftp = ftplib.FTP()
    ftp.connect(host, FTP_PORT, timeout=15)
    ftp.login()
    return ftp


def ftp_put_bytes(ftp, remote, data):
    ftp.storbinary("STOR " + remote, io.BytesIO(data))


def ftp_get_text(ftp, remote):
    buf = io.BytesIO()
    ftp.retrbinary("RETR " + remote, buf.write)
    return buf.getvalue().decode("utf-8", "replace")




def send_payload(host):
    if not ELF_PATH.is_file():
        return {"ok": False, "error": "out/ps5-discord-ng.elf not found - build it first"}
    data = ELF_PATH.read_bytes()
    try:
        with socket.create_connection((host, ELF_PORT), timeout=10) as s:
            s.sendall(data)
    except OSError as e:
        return {"ok": False, "error": "elfldr :%d send failed: %s" % (ELF_PORT, e)}
    return {"ok": True, "bytes": len(data)}



def api_probe(host):
    return {"host": host, "elfldr_9021": tcp_probe(host, ELF_PORT),
            "ftpsrv_2121": tcp_probe(host, FTP_PORT)}


def api_status(host):
    if not tcp_probe(host, FTP_PORT, timeout=3.0):
        return {"ok": False, "error": "ftpsrv :%d unreachable" % FTP_PORT}
    try:
        ftp = ftp_connect(host)
    except OSError as e:
        return {"ok": False, "error": "FTP connect failed: %s" % e}
    try:
        state = ""
        log = ""
        try:
            state = ftp_get_text(ftp, DATA_DIR + "/state.txt")
        except ftplib.all_errors:
            pass
        try:
            log = ftp_get_text(ftp, DATA_DIR + "/discord_ng.log")
        except ftplib.all_errors:
            pass
        return {"ok": True, "state": state, "log": log}
    finally:
        try:
            ftp.quit()
        except Exception:
            pass


def api_set_token(host, token, tok_type):
    token = (token or "").strip()
    if not token:
        return {"ok": False, "error": "empty token"}
    tok_type = (tok_type or "raw").lower()
    if tok_type not in ("raw", "bearer"):
        tok_type = "raw"
    low = token.lower()
    if low.startswith("bearer "):
        token = token[7:]
        tok_type = "bearer"
    elif low.startswith("raw "):
        token = token[4:]
        tok_type = "raw"
    try:
        ftp = ftp_connect(host)
    except OSError as e:
        return {"ok": False, "error": "FTP connect failed: %s" % e}
    try:
        try:
            ftp.mkd(DATA_DIR)
        except ftplib.all_errors:
            pass
        ftp_put_bytes(ftp, DATA_DIR + "/token.txt", token.encode("utf-8"))
        ftp_put_bytes(ftp, DATA_DIR + "/mode.txt", tok_type.encode("utf-8"))
    finally:
        try:
            ftp.quit()
        except Exception:
            pass
    result = send_payload(host)
    result["token"] = "uploaded token.txt (%d chars, mode=%s) - payload sent" % (
        len(token), tok_type)
    return result


def api_reauth(host):
    try:
        ftp = ftp_connect(host)
    except OSError as e:
        return {"ok": False, "error": "FTP connect failed: %s" % e}
    try:
        ftp_put_bytes(ftp, DATA_DIR + "/reauth", b"")
    finally:
        try:
            ftp.quit()
        except Exception:
            pass
    return send_payload(host)


class Handler(http.server.BaseHTTPRequestHandler):
    def _json(self, obj, code=200):
        body = json.dumps(obj).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _body(self):
        n = int(self.headers.get("Content-Length") or 0)
        if n <= 0:
            return {}
        try:
            return json.loads(self.rfile.read(n).decode("utf-8"))
        except ValueError:
            return {}

    def _host_from_qs(self):
        qs = self.path.split("?", 1)[-1]
        for kv in qs.split("&"):
            if kv.startswith("host="):
                return kv[5:]
        return None

    def do_GET(self):
        path = self.path.split("?", 1)[0]
        if path == "/api/probe":
            host = self._host_from_qs()
            if not host:
                return self._json({"error": "missing host"}, 400)
            return self._json(api_probe(host))
        if path == "/api/status":
            host = self._host_from_qs()
            if not host:
                return self._json({"error": "missing host"}, 400)
            return self._json(api_status(host))
        if path in ("/", "/index.html"):
            f = WEB_DIR / "index.html"
            if f.is_file():
                body = f.read_bytes()
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
            else:
                self._json({"error": "web/index.html missing"}, 404)
            return
        self._json({"error": "not found"}, 404)

    def do_POST(self):
        body = self._body()
        host = body.get("host")
        if not host:
            return self._json({"error": "missing host"}, 400)
        path = self.path.split("?", 1)[0]
        if path == "/api/send-payload":
            return self._json(send_payload(host))
        if path == "/api/set-token":
            return self._json(api_set_token(host, body.get("token"), body.get("type")))
        if path == "/api/reauth":
            return self._json(api_reauth(host))
        self._json({"error": "not found"}, 404)

    def log_message(self, fmt, *args):
        print("[serve] " + fmt % args)


def main():
    srv = http.server.ThreadingHTTPServer(("0.0.0.0", 8000), Handler)
    print("ps5-discord-ng PC companion: http://localhost:8000")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()


