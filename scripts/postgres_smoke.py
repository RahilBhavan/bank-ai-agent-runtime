"""Exercise a fresh pinned PostgreSQL container; run under the workload gate.

No host/network credentials, published ports or mounts. Removes only its own
randomly named container and anonymous volume; never touches existing services.
"""
import json
from pathlib import Path
import subprocess
import time
import uuid

ROOT = Path(__file__).resolve().parents[1]


def run(*args: str) -> str:
    return subprocess.run(args, check=True, capture_output=True,
                          text=True, timeout=60).stdout.strip()


def main() -> None:
    stack = json.loads((ROOT / "dev-stack.json").read_text())
    name = "bank-agent-s0-" + uuid.uuid4().hex
    nonce = uuid.uuid4().hex
    result = None
    try:
        run("docker", "run", "--detach", "--pull=never", "--name", name,
            "--label", "project=bank-ai-agent-runtime", "--label", "owner=" + nonce,
            "--network", "none",
            "--memory", "256m", "--cpus", "0.5", "--pids-limit", "128",
            "--shm-size", "32m", "-e", "POSTGRES_HOST_AUTH_METHOD=trust",
            stack["postgres_image"])
        def ready() -> None:
            for _ in range(100):
                result = subprocess.run(["docker", "exec", name, "pg_isready", "-U", "postgres"],
                                        capture_output=True, timeout=5)
                if result.returncode == 0:
                    # pg_isready also sees the temporary initialization server.
                    # Wait until the entrypoint has exec-ed the final server.
                    if run("docker", "exec", name, "cat", "/proc/1/comm") == "postgres":
                        return
                time.sleep(0.2)
            raise RuntimeError("owned_postgres_not_ready")
        def sql(statement: str) -> str:
            return run("docker", "exec", name, "psql", "-U", "postgres", "-XAt",
                       "-v", "ON_ERROR_STOP=1", "-c", statement)
        ready()
        version = sql("SHOW server_version")
        if int(version.split(".")[0]) != stack["postgres_major"]:
            raise RuntimeError("unexpected_postgres_major")
        sql("CREATE TABLE smoke (id integer PRIMARY KEY, note text NOT NULL);")
        sql("BEGIN; INSERT INTO smoke VALUES (1, 'committed'); COMMIT;")
        sql("BEGIN; INSERT INTO smoke VALUES (2, 'rolled-back'); ROLLBACK;")
        if sql("SELECT id || ':' || note FROM smoke ORDER BY id") != "1:committed":
            raise RuntimeError("transaction_smoke_failed")
        run("docker", "restart", name)
        ready()
        if sql("SELECT id || ':' || note FROM smoke ORDER BY id") != "1:committed":
            raise RuntimeError("restart_smoke_failed")
        result = {"kind": "passed", "server_version": version,
                          "image": stack["postgres_image"], "commit_rollback_restart": True,
                          "scope": "database availability smoke, not application ACs"}
    finally:
        # docker run itself can time out after creating the container. Reconcile
        # by this invocation's random ownership label even if its reply was lost.
        inspect = subprocess.run(["docker", "inspect", "--format",
                                  '{{index .Config.Labels "owner"}}', name],
                                 capture_output=True, text=True, timeout=15)
        if inspect.returncode == 0:
            if inspect.stdout.strip() != nonce:
                raise RuntimeError("container_ownership_mismatch")
            run("docker", "rm", "--force", "--volumes", name)
        elif "No such" not in inspect.stderr:
            raise RuntimeError("container_cleanup_unconfirmed")
    print(json.dumps(result))


if __name__ == "__main__":
    main()
