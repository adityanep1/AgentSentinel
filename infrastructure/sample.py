"""Collect bounded queue and active-run samples while Locust drives the isolated lab."""
import re
import time
from pathlib import Path

import httpx

token = Path(".env.scrape").read_text(encoding="ascii")
samples = []
with httpx.Client(base_url="http://127.0.0.1:59000", trust_env=False, timeout=3) as client:
    for _ in range(60):
        data = client.get("/metrics", headers={"Authorization": "Bearer " + token}).raise_for_status().text
        depth = float(re.search(r"(?m)^lab_queue ([^\n]+)", data)[1])
        counts = dict(re.findall(r'lab_active\{state="(\w+)"\} ([\d.]+)', data))
        samples.append((depth, float(counts["queued"]), float(counts["running"])))
        time.sleep(.25)
print("samples, peak pending messages, queued, running", len(samples),
      *[max(column) for column in zip(*samples)])
