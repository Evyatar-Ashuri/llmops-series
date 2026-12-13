#!/usr/bin/env python3
"""Delete every point in the local Qdrant collection.

The shell reset command runs this inside the Compose network. The endpoint is
fixed to the local ``qdrant`` service. Collection configuration and payload
indexes are left in place.
"""

from __future__ import annotations

import json
import sys
import urllib.error
import urllib.parse
import urllib.request

COLLECTION = "document_chunks"
QDRANT_URL = "http://qdrant:6333"
SCROLL_LIMIT = 256
MAX_BATCHES = 100_000


def fail(message: str) -> None:
    print(f"error: {message}", file=sys.stderr)
    raise SystemExit(1)


def request(method: str, path: str, body: dict | None = None) -> tuple[int, dict]:
    if not path.startswith(f"/collections/{COLLECTION}"):
        fail("refusing unexpected Qdrant path")

    url = f"{QDRANT_URL}{path}"
    parsed = urllib.parse.urlsplit(url)
    if (
        parsed.scheme != "http"
        or parsed.hostname != "qdrant"
        or parsed.port != 6333
        or parsed.username is not None
        or parsed.password is not None
    ):
        fail("refusing unexpected Qdrant endpoint")

    data = None if body is None else json.dumps(body).encode("utf-8")
    headers = {"Content-Type": "application/json"} if data is not None else {}
    req = urllib.request.Request(url, data=data, method=method, headers=headers)

    try:
        with urllib.request.urlopen(req, timeout=120) as response:
            raw = response.read()
            code = response.status
    except urllib.error.HTTPError as exc:
        raw = exc.read()
        code = exc.code
    except urllib.error.URLError:
        fail("Qdrant is unreachable at qdrant:6333")

    if not raw:
        payload: dict = {}
    else:
        try:
            decoded = json.loads(raw.decode("utf-8"))
        except json.JSONDecodeError:
            fail(f"Qdrant returned a non-JSON response (HTTP {code})")
        if not isinstance(decoded, dict):
            fail(f"Qdrant returned an unexpected response (HTTP {code})")
        payload = decoded

    return code, payload


def require_ok(code: int, payload: dict, action: str) -> dict:
    if code != 200 or payload.get("status") != "ok":
        fail(f"Qdrant {action} failed (HTTP {code})")
    result = payload.get("result")
    if not isinstance(result, dict):
        fail(f"Qdrant {action} returned an unexpected result")
    return result


def exact_count() -> int:
    code, payload = request(
        "POST",
        f"/collections/{COLLECTION}/points/count",
        {"exact": True},
    )
    result = require_ok(code, payload, "count")
    count = result.get("count")
    if not isinstance(count, int) or count < 0:
        fail("Qdrant count was not a valid number")
    return count


def collection_state() -> dict:
    code, payload = request("GET", f"/collections/{COLLECTION}")
    if code == 404:
        return {
            "exists": False,
            "points_count": 0,
            "config": None,
            "payload_schema": None,
        }
    result = require_ok(code, payload, "collection lookup")
    if "config" not in result or "payload_schema" not in result:
        fail("Qdrant collection metadata is missing configuration")
    return {
        "exists": True,
        "points_count": exact_count(),
        "config": result["config"],
        "payload_schema": result["payload_schema"],
    }


def scroll_ids() -> list[str | int]:
    code, payload = request(
        "POST",
        f"/collections/{COLLECTION}/points/scroll",
        {
            "limit": SCROLL_LIMIT,
            "with_payload": False,
            "with_vector": False,
        },
    )
    result = require_ok(code, payload, "scroll")
    points = result.get("points")
    if not isinstance(points, list):
        fail("Qdrant scroll returned an unexpected point list")

    ids: list[str | int] = []
    for point in points:
        if not isinstance(point, dict) or "id" not in point:
            fail("Qdrant scroll returned a point without an id")
        point_id = point["id"]
        if not isinstance(point_id, (str, int)):
            fail("Qdrant scroll returned an unsupported point id")
        ids.append(point_id)
    return ids


def delete_ids(ids: list[str | int]) -> None:
    code, payload = request(
        "POST",
        f"/collections/{COLLECTION}/points/delete?wait=true",
        {"points": ids},
    )
    require_ok(code, payload, "delete")


def delete_all_points() -> None:
    previous: int | None = None
    for _ in range(MAX_BATCHES):
        count = exact_count()
        if count == 0:
            return
        if previous is not None and count >= previous:
            fail("Qdrant point count did not decrease")
        previous = count

        ids = scroll_ids()
        if not ids:
            fail("Qdrant reported points but returned none to delete")
        delete_ids(ids)

    fail("Qdrant delete exceeded the batch limit")


def canonical(value: object) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"))


def assert_preserved(before: dict, after: dict) -> None:
    if before["exists"] != after["exists"]:
        fail("Qdrant collection existence changed")
    if not before["exists"]:
        if after["points_count"] != 0:
            fail("Qdrant collection is missing but reported points")
        return
    if canonical(before["config"]) != canonical(after["config"]):
        fail("Qdrant collection configuration changed")
    if canonical(before["payload_schema"]) != canonical(after["payload_schema"]):
        fail("Qdrant payload indexes changed")
    if after["points_count"] != 0:
        fail("Qdrant collection still has points")


def emit(state: dict) -> None:
    print(json.dumps(state, sort_keys=True), flush=True)


def main(argv: list[str]) -> int:
    if len(argv) != 3 or argv[1] not in {"export", "delete"} or argv[2] != COLLECTION:
        print(
            "usage: reset_qdrant.py export|delete document_chunks",
            file=sys.stderr,
        )
        return 2

    before = collection_state()
    if argv[1] == "export":
        emit(before)
        return 0

    if before["exists"] and before["points_count"] > 0:
        delete_all_points()

    after = collection_state()
    assert_preserved(before, after)
    emit(after)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
