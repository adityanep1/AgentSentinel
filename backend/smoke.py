"""Check the running local stack using one disposable synthetic account."""
import secrets
from uuid import uuid4

import httpx


def main() -> None:
    credentials = {"username": "lab" + uuid4().hex, "password": secrets.token_urlsafe(32)}
    with httpx.Client(base_url="http://127.0.0.1:58000/api/v1/", timeout=35, trust_env=False) as client:
        client.get("ready").raise_for_status()
        client.post("auth/register", json=credentials).raise_for_status()
        token = client.post("auth/login", json=credentials).raise_for_status().json()["access_token"]
        client.headers["Authorization"] = "Bearer " + token
        exp = client.post("experiments", json={}).raise_for_status().json()
        path = "experiments/" + exp["id"]
        run = client.post(path + "/run").raise_for_status()
        events = client.get(path + "/stream").raise_for_status().text
        rows = client.get(path + "/results").raise_for_status().json()
        if run.status_code != 202 or "event: completed" not in events or len(rows) != 24:
            raise RuntimeError("Unexpected experiment outcome")
        print("202 accepted, completed SSE, 24 persisted cases")


if __name__ == "__main__":
    main()
