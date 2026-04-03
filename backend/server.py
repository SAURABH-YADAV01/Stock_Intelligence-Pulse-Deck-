from __future__ import annotations

import mimetypes
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from .config import STATIC_DIR
from .db import ensure_database
from .http_utils import json_response, text_response
from .services import (
    compare_symbols,
    get_assistant_response,
    get_companies,
    get_insights,
    get_market_overview,
    get_symbol_data,
    get_symbol_summary,
)


class StockRequestHandler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path.rstrip("/") or "/"
        query = parse_qs(parsed.query)

        if path == "/":
            self.serve_index()
            return
        if path.startswith("/frontend/"):
            self.serve_static(path)
            return
        if path == "/health":
            json_response(self, {"status": "ok"})
            return
        if path == "/companies":
            json_response(self, get_companies())
            return
        if path.startswith("/data/"):
            self.handle_data(path.split("/")[-1], query)
            return
        if path.startswith("/summary/"):
            self.handle_summary(path.split("/")[-1])
            return
        if path == "/compare":
            self.handle_compare(query)
            return
        if path == "/market-overview":
            json_response(self, get_market_overview())
            return
        if path.startswith("/insights/"):
            self.handle_insights(path.split("/")[-1])
            return
        if path == "/assistant":
            self.handle_assistant(query)
            return

        json_response(self, {"error": "Not found"}, status=HTTPStatus.NOT_FOUND)

    def log_message(self, format: str, *args) -> None:
        return

    def serve_index(self) -> None:
        index_path = STATIC_DIR / "index.html"
        if not index_path.exists():
            text_response(self, "Dashboard not found", "text/plain; charset=utf-8", status=404)
            return
        text_response(self, index_path.read_text(encoding="utf-8"), "text/html; charset=utf-8")

    def serve_static(self, path: str) -> None:
        relative_path = path.removeprefix("/frontend/")
        asset_path = (STATIC_DIR / relative_path).resolve()
        static_root = STATIC_DIR.resolve()

        if static_root not in asset_path.parents and asset_path != static_root:
            text_response(self, "Invalid asset path", "text/plain; charset=utf-8", status=400)
            return

        if not asset_path.exists() or not asset_path.is_file():
            text_response(self, "Asset not found", "text/plain; charset=utf-8", status=404)
            return

        content_type, _ = mimetypes.guess_type(str(asset_path))
        body = asset_path.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", content_type or "application/octet-stream")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def handle_data(self, symbol: str, query: dict[str, list[str]]) -> None:
        days = int(query.get("days", ["30"])[0])
        symbol = symbol.upper()
        rows = get_symbol_data(symbol, days)
        if not rows:
            json_response(self, {"error": f"Unknown symbol: {symbol}"}, status=404)
            return
        json_response(self, list(reversed(rows)))

    def handle_summary(self, symbol: str) -> None:
        symbol = symbol.upper()
        summary = get_symbol_summary(symbol)
        if not summary:
            json_response(self, {"error": f"Unknown symbol: {symbol}"}, status=404)
            return
        json_response(self, summary)

    def handle_compare(self, query: dict[str, list[str]]) -> None:
        symbol1 = query.get("symbol1", [""])[0].upper()
        symbol2 = query.get("symbol2", [""])[0].upper()
        if not symbol1 or not symbol2:
            json_response(self, {"error": "symbol1 and symbol2 are required"}, status=400)
            return

        comparison = compare_symbols(symbol1, symbol2)
        if not comparison:
            json_response(self, {"error": "One or both symbols are invalid"}, status=404)
            return
        json_response(self, comparison)

    def handle_insights(self, symbol: str) -> None:
        symbol = symbol.upper()
        insights = get_insights(symbol)
        if not insights:
            json_response(self, {"error": f"Unknown symbol: {symbol}"}, status=404)
            return
        json_response(self, insights)

    def handle_assistant(self, query: dict[str, list[str]]) -> None:
        symbol = query.get("symbol", [""])[0].upper()
        question = query.get("question", [""])[0]
        if not symbol:
            json_response(self, {"error": "symbol is required"}, status=400)
            return

        payload = get_assistant_response(symbol, question)
        if not payload:
            json_response(self, {"error": f"Unknown symbol: {symbol}"}, status=404)
            return
        json_response(self, payload)


def run(host: str = "127.0.0.1", port: int = 8000) -> None:
    ensure_database()
    try:
        server = ThreadingHTTPServer((host, port), StockRequestHandler)
    except OSError as error:
        if error.errno == 48:
            raise OSError(
                error.errno,
                f"Address already in use for http://{host}:{port}. "
                f"Set STOCK_PORT to a different port, for example: STOCK_PORT=8001 python3 main.py",
            ) from error
        raise
    print(f"Serving Stock Data Intelligence Dashboard on http://{host}:{port}")
    server.serve_forever()
