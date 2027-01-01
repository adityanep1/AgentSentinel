"""Opt-in fault drill against dedicated sentinel6 only. Never remove volumes."""
import os
import subprocess
import time
from secrets import token_urlsafe
from uuid import uuid4

import httpx
from sqlalchemy import text

from backend.app.database.session import engine

ROOT = "http://127.0.0.1:59080/api/v1/"


def compose(*args: str) -> None:
    subprocess.run(["docker", "compose", "-p", "sentinel6", *args], check=True, timeout=100)


def main() -> None:
    if (os.getenv("COMPOSE_PROJECT_NAME") != "sentinel6" or engine.url.port != 55438
            or engine.url.host != "127.0.0.1" or os.getenv("STALE_SECONDS") != "20"):
        raise RuntimeError("Use the dedicated acceptance project")
    with httpx.Client(base_url=ROOT, trust_env=False, timeout=12) as client:
        credentials = dict(username="lab" + uuid4().hex, password=token_urlsafe(20))
        client.post("auth/register", json=credentials).raise_for_status()
        token = client.post("auth/login", json=credentials).raise_for_status().json()["access_token"]
        client.headers["Authorization"] = "Bearer " + token

        def submit() -> str:
            path = "experiments/" + client.post("experiments", json={}).raise_for_status().json()["id"]
            client.post(path + "/run").raise_for_status()
            return path

        def wait(path: str, expected: str) -> None:
            for _ in range(200):
                if client.get(path).raise_for_status().json()["status"] == expected:
                    print(expected, flush=True)
                    return
                time.sleep(.25)
            raise RuntimeError("Transition timeout")

        # Hold a transaction-scoped lock only in this private, synthetic database.
        try:
            with engine.connect() as conn:
                conn.execute(text("SET LOCAL lock_timeout = '3s'"))
                conn.execute(text("LOCK TABLE cases IN SHARE MODE"))
                interrupted = submit()
                wait(interrupted, "running")
                compose("kill", "-s", "SIGKILL", "worker")
        finally:
            compose("up", "-d", "--wait", "worker")
        wait(interrupted, "failed")
        try:
            compose("stop", "worker")
            cancelled = submit()
            with client.stream("GET", cancelled + "/stream") as response:
                assert next(response.iter_lines()) == "id: 1"
            client.post(cancelled + "/cancel").raise_for_status()
            stream = client.get(cancelled + "/stream", headers={"Last-Event-ID": "1"})
            assert "event: cancelled" in stream.text and "id: 1\n" not in stream.text
            print("SSE resume and cancellation passed")
        finally:
            compose("up", "-d", "--wait", "worker")
        completed = submit()
        wait(completed, "completed")
        try:
            compose("stop", "redis")
            assert client.get("ready").status_code == 503
        finally:
            compose("up", "-d", "--wait", "redis")
        compose("restart", "postgres")
        for _ in range(40):
            if client.get("ready").is_success:
                break
            time.sleep(1)
        assert len(client.get(completed + "/results").raise_for_status().json()) == 24
        print("PostgreSQL persistence passed")
        wait(submit(), "completed")
        client.post("auth/logout").raise_for_status()
        assert client.get(completed).status_code == 401
        print("Redis recovery and token revocation passed")


if __name__ == "__main__":
    main()
