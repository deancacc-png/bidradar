from __future__ import annotations

import json
import time
import urllib.error
import urllib.request

UA = "BidRadar/0.1 (+https://github.com/deancacc-png/bidradar)"


def request_json(url: str, data: dict | None = None, retries: int = 3, timeout: int = 60):
    body = json.dumps(data).encode() if data is not None else None
    headers = {"User-Agent": UA, "Accept": "application/json"}
    if body is not None:
        headers["Content-Type"] = "application/json"
    last = None
    for attempt in range(retries):
        req = urllib.request.Request(url, data=body, headers=headers, method="POST" if body else "GET")
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            last = e
            if e.code in (400, 401, 403, 404):
                raise
        except (urllib.error.URLError, TimeoutError) as e:
            last = e
        time.sleep(2 ** attempt * 3)
    raise last
