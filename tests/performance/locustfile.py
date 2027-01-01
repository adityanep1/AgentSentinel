"""One bounded synthetic workload. Invoke through the documented runner only."""
from secrets import token_urlsafe
from uuid import uuid4

import gevent
from locust import HttpUser, constant, events, task

TARGET = "http://127.0.0.1:59080"


@events.init.add_listener
def restrict(environment, **kwargs):
    options = environment.parsed_options
    if (environment.host not in (None, TARGET) or not options.headless
            or not 1 <= options.num_users <= 3 or not 0 < options.run_time <= 30):
        raise SystemExit("Use 1–3 users for at most 30s on sentinel6")


class Lab(HttpUser):
    host = TARGET
    wait_time = constant(2)

    def on_start(self):
        if self.host != TARGET:
            raise SystemExit("Local lab only")
        self.client.trust_env = False
        credentials = {"username": "lab" + uuid4().hex, "password": token_urlsafe(20)}
        self.client.post("/api/v1/auth/register", json=credentials, allow_redirects=False, timeout=5)
        auth = self.client.post("/api/v1/auth/login", json=credentials, allow_redirects=False, timeout=5)
        self.client.headers["Authorization"] = "Bearer " + auth.json()["access_token"]

    @task
    def experiment(self):
        path = "/api/v1/experiments"
        created = self.client.post(path, json={}, timeout=5, allow_redirects=False)
        if created.status_code != 201:
            return
        detail = path + "/" + created.json()["id"]
        self.client.post(detail + "/run", json={}, name="submit", timeout=5, allow_redirects=False)
        for _ in range(20):
            gevent.sleep(0.2)
            with self.client.get(detail, name="progress", timeout=5, allow_redirects=False,
                                 catch_response=True) as response:
                if response.status_code != 200:
                    return
                status = response.json()["status"]
                if status == "completed":
                    return
                if status in ("failed", "cancelled") or _ == 19:
                    response.failure("unfinished job")
                    return
