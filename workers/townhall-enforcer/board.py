"""The few CranBania calls the Town Hall needs, using only the standard library."""

from __future__ import annotations

import json
import urllib.request


class Board:
    def __init__(self, url: str, api_key: str) -> None:
        if not url.startswith(("http://", "https://")):
            raise ValueError(f"board URL must be http(s), got {url!r}")
        self.url = url.rstrip("/")
        self.api_key = api_key

    def _call(self, method: str, path: str, body: dict | None = None) -> dict:
        request = urllib.request.Request(
            self.url + path,
            data=None if body is None else json.dumps(body).encode(),
            method=method,
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.api_key}",
            },
        )
        with urllib.request.urlopen(request, timeout=20) as response:  # noqa: S310 - http(s) checked
            return json.loads(response.read() or b"{}")

    def cards(self) -> list[dict]:
        return self._call("GET", "/api/cards")["cards"]

    def create(self, card: dict) -> dict:
        return self._call("POST", "/api/cards", card)["card"]

    def move(self, card_id: str, column: str) -> None:
        self._call("POST", f"/api/cards/{card_id}/move", {"columnId": column, "order": 0})

    def comment(self, card_id: str, message: str) -> None:
        self._call(
            "POST", f"/api/cards/{card_id}/comments", {"message": message, "actor": "town-hall"}
        )
