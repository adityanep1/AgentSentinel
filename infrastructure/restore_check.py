"""Read-only sentinel6 backup drill. Restore only into a new, networkless tmpfs cluster."""
import os
import secrets
import subprocess
import time
from uuid import uuid4


def docker(*args: str, data: bytes | None = None, env: dict[str, str] | None = None) -> bytes:
    result = subprocess.run(["docker", *args], input=data, capture_output=True, env=env, timeout=150)
    if result.returncode:
        # Do not print SQL errors, dump contents, or environment values.
        raise RuntimeError(f"Docker {args[0]} failed ({result.returncode})")
    return result.stdout.strip() if data is not None else result.stdout


def fingerprint(container: str) -> dict[str, str]:
    rows = {}
    for table in ("alembic_version", "users", "tokens", "experiments", "cases", "events"):
        sql = f"""SELECT count(*), encode(sha256(convert_to(
            coalesce(string_agg(d, '' ORDER BY d), ''), 'UTF8')), 'hex')
            FROM (SELECT encode(sha256(convert_to(to_jsonb(t)::text, 'UTF8')), 'hex') d
                  FROM {table} t) hashes"""
        rows[table] = docker("exec", container, "psql", "-XAt", "-U", "sentinel",
                             "-d", "sentinel", "-c", sql).decode().strip()
    return rows


def main() -> None:
    source = "sentinel6-postgres-1"
    project = docker("inspect", "-f", '{{index .Config.Labels "com.docker.compose.project"}}', source)
    if project.strip() != b"sentinel6":
        raise RuntimeError("Unexpected source project")
    image = docker("inspect", "-f", "{{.Image}}", source).decode().strip()
    target = "sentinel-restore-" + uuid4().hex
    before = fingerprint(source)
    if any(int(before[t].split("|")[0]) == 0 for t in ("experiments", "cases")):
        raise RuntimeError("A populated acceptance database is required")
    archive = docker("exec", source, "pg_dump", "-U", "sentinel", "-Fc", "sentinel")
    docker("run", "--rm", "-d", "--name", target, "--network", "none",
           "--tmpfs", "/var/lib/postgresql/data:rw,size=256m", "--memory", "512m",
           "-e", "POSTGRES_USER=sentinel", "-e", "POSTGRES_PASSWORD", image,
           env={**os.environ, "POSTGRES_PASSWORD": secrets.token_hex(32)})
    try:
        for _ in range(60):
            try:
                docker("exec", target, "pg_isready", "-h", "127.0.0.1", "-U", "sentinel")
                break
            except RuntimeError:
                time.sleep(1)
        else:
            raise RuntimeError("Temporary cluster startup timeout")
        docker("exec", "-i", target, "pg_restore", "-U", "sentinel", "-d", "sentinel",
               "--exit-on-error", "--single-transaction", data=archive)
        after = fingerprint(target)
        if before != after:
            raise RuntimeError("Mismatch or concurrent writes. Repeat on an idle lab.")
        print("All table fingerprints match.", len(archive), "archive bytes")
        for table, result in after.items():
            print(table, result.split("|")[0])
    finally:
        docker("stop", target)


if __name__ == "__main__":
    main()
