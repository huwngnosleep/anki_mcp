"""MCP server: check từ đã có trong Anki deck chưa (qua AnkiConnect)."""
import json
import re
import urllib.request

from mcp.server.mcpserver import MCPServer

ANKI_URL = "http://127.0.0.1:8765"
mcp = MCPServer("anki")


def _ac(action: str, **params):
    body = json.dumps({"action": action, "version": 6, "params": params}).encode("utf-8")
    req = urllib.request.Request(ANKI_URL, data=body, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=10) as r:
        res = json.loads(r.read().decode("utf-8"))
    if res.get("error"):
        raise RuntimeError(res["error"])
    return res["result"]


def _esc(s: str) -> str:
    return s.replace("\\", "\\\\").replace('"', '\\"')


def _clean(html: str) -> str:
    return re.sub(r"<[^>]+>", "", html).replace("&nbsp;", " ").strip()


@mcp.tool()
def check_words(words: list[str], deck: str | None = "Chinese", field: str | None = "Word") -> dict:
    """Check danh sách từ đã có trong Anki chưa.

    Args:
        words: các từ cần check.
        deck: tên deck, mặc định "Chinese". Truyền null = tìm toàn bộ collection.
        field: tên field chứa từ, mặc định "Word" (match chính xác).
               Truyền null = match chứa chuỗi ở mọi field.
    """
    out = {}
    for w in words:
        term = f'"{field}:{_esc(w)}"' if field else f'"{_esc(w)}"'
        query = f'{term} "deck:{_esc(deck)}"' if deck else term
        cards = _ac("findCards", query=query)
        infos = _ac("cardsInfo", cards=cards[:5]) if cards else []
        out[w] = {
            "exists": bool(cards),
            "count": len(cards),
            "matches": [
                {"deck": c["deckName"],
                 "fields": {k: _clean(v["value"]) for k, v in c["fields"].items()}}
                for c in infos
            ],
        }
    return out


if __name__ == "__main__":
    mcp.run()