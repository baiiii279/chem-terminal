from __future__ import annotations

import json
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

from engine.load import load_scene
from engine.server import Terminal, build_terminal, dumps

WEB = Path(__file__).resolve().parents[2] / "web"
DOMAIN = Path(__file__).resolve().parents[2] / "domain" / "chem-lab"

_CONTENT = {
    ".html": "text/html; charset=utf-8",
    ".js": "application/javascript; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".json": "application/json; charset=utf-8",
}


class Handler(BaseHTTPRequestHandler):
    terminal: Terminal

    def log_message(self, fmt: str, *args: Any) -> None:
        pass

    def _send(self, code: int, body: bytes,
              content_type: str = "application/json; charset=utf-8") -> None:
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _json(self, code: int, obj: Any) -> None:
        self._send(code, dumps(obj).encode("utf-8"))

    def _body(self) -> dict[str, Any]:
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length) if length else b"{}"
        data: dict[str, Any] = json.loads(raw.decode("utf-8") or "{}")
        return data

    def do_GET(self) -> None:
        path = self.path.split("?", 1)[0]
        if path == "/api/scene":
            self._json(200, self.terminal.scene_payload())
            return
        if path == "/api/state":
            self._json(200, self.terminal.state_message())
            return
        if path == "/api/log":
            self._json(200, {"messages": self.terminal.log})
            return
        if path == "/":
            self._serve_file("index.html")
            return
        self._serve_file(path.lstrip("/"))

    def _serve_file(self, rel: str) -> None:
        target = (WEB / rel).resolve()
        if not str(target).startswith(str(WEB.resolve())) or \
                not target.is_file():
            self._json(404, {"error": "找不到这个文件"})
            return
        suffix = target.suffix.lower()
        self._send(200, target.read_bytes(),
                   _CONTENT.get(suffix, "application/octet-stream"))

    def do_POST(self) -> None:
        path = self.path.split("?", 1)[0]
        try:
            body = self._body()
        except ValueError:
            self._json(400, {"error": "正文不是合法 JSON"})
            return
        if path == "/api/state":
            try:
                people = body.get("people_present")
                msg = self.terminal.apply_state(
                    dict(body.get("values", {})),
                    None if people is None else list(people),
                    list(body.get("people_add") or []),
                    list(body.get("people_remove") or []))
            except ValueError as exc:
                self._json(400, {"error": str(exc)})
                return
            self._json(200, msg)
            return
        if path == "/api/request":
            card = body.get("identity", {}).get("card")
            target = body.get("target", {}).get("id")
            utterance = body.get("utterance")
            if not isinstance(card, str) or not isinstance(target, str) \
                    or not isinstance(utterance, str):
                self._json(400, {"error": "缺身份、对象或动作意图"})
                return
            self._json(200, self.terminal.handle_request(
                card=card, target=target, utterance=utterance))
            return
        self._json(404, {"error": "没有这个接口"})


def create_server(host: str = "127.0.0.1", port: int = 8020,
                  domain: Path = DOMAIN) -> ThreadingHTTPServer:
    scene = load_scene(domain)
    handler = type("BoundHandler", (Handler,), {"terminal": build_terminal(scene)})
    return ThreadingHTTPServer((host, port), handler)


def main(argv: list[str] | None = None) -> int:
    args = list(argv if argv is not None else sys.argv[1:])
    port = int(args[0]) if args else 8020
    server = create_server(port=port)
    print(f"终端服务已起：http://127.0.0.1:{port}/")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
