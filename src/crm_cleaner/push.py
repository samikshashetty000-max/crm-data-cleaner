"""Push cleaned contacts to a REST API in batches.

Uses only the standard library so the tool has no runtime dependencies.
Works with any endpoint that accepts a JSON array of contacts via POST,
e.g. a small Azure Function / webhook in front of your CRM.
"""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.request
from collections.abc import Callable, Iterable, Iterator
from dataclasses import dataclass, field

RETRYABLE = {429, 500, 502, 503, 504}


@dataclass
class PushResult:
    sent: int = 0
    batches: int = 0
    failed_batches: list[int] = field(default_factory=list)


def batched(items: list[dict], size: int) -> Iterator[list[dict]]:
    for i in range(0, len(items), size):
        yield items[i : i + size]


def _post(url: str, payload: bytes, headers: dict[str, str], timeout: float) -> int:
    req = urllib.request.Request(url, data=payload, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status
    except urllib.error.HTTPError as e:
        return e.code


def push_contacts(
    rows: Iterable[dict],
    url: str,
    token: str | None = None,
    batch_size: int = 100,
    max_retries: int = 3,
    timeout: float = 30.0,
    dry_run: bool = False,
    sender: Callable[[str, bytes, dict[str, str], float], int] = _post,
    sleep: Callable[[float], None] = time.sleep,
) -> PushResult:
    """POST rows in batches, retrying 429/5xx with exponential backoff.

    ``sender`` and ``sleep`` are injectable so the retry logic is unit-testable
    without a network.
    """
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    result = PushResult()
    for number, batch in enumerate(batched(list(rows), batch_size), start=1):
        result.batches += 1
        if dry_run:
            result.sent += len(batch)
            continue
        payload = json.dumps(batch).encode("utf-8")
        for attempt in range(max_retries + 1):
            status = sender(url, payload, headers, timeout)
            if 200 <= status < 300:
                result.sent += len(batch)
                break
            if status not in RETRYABLE or attempt == max_retries:
                result.failed_batches.append(number)
                break
            sleep(2**attempt)
    return result
