"""Exercise a fresh pinned PostgreSQL container; run under the workload gate.

No host/network credentials, published ports or mounts. Removes only its own
randomly named container and anonymous volume; never touches existing services.
"""
import json
from pathlib import Path
import time
import uuid

from owned_postgres import OwnedPostgres

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    stack = json.loads((ROOT / "dev-stack.json").read_text())
    nonce = uuid.uuid4().hex
    result = None
    controller = OwnedPostgres(nonce)
    print(json.dumps({'owned_container':controller.name,'owner_nonce':nonce}),flush=True)
    try:
        controller.create(stack['postgres_image'])
        controller.start()
        def ready() -> None:
            for _ in range(100):
                if controller.execute(['cat','/proc/1/comm']) == 'postgres':
                    if controller.execute(['pg_isready','-U','postgres']):
                        return
                time.sleep(0.2)
            raise RuntimeError("owned_postgres_not_ready")
        def sql(statement: str) -> str:
            return controller.execute(["psql", "-U", "postgres", "-XAt",
                       "-v", "ON_ERROR_STOP=1", "-c", statement])
        ready()
        version = sql("SHOW server_version")
        if int(version.split(".")[0]) != stack["postgres_major"]:
            raise RuntimeError("unexpected_postgres_major")
        sql("CREATE TABLE smoke (id integer PRIMARY KEY, note text NOT NULL);")
        sql("BEGIN; INSERT INTO smoke VALUES (1, 'committed'); COMMIT;")
        sql("BEGIN; INSERT INTO smoke VALUES (2, 'rolled-back'); ROLLBACK;")
        if sql("SELECT id || ':' || note FROM smoke ORDER BY id") != "1:committed":
            raise RuntimeError("transaction_smoke_failed")
        controller.restart()
        ready()
        if sql("SELECT id || ':' || note FROM smoke ORDER BY id") != "1:committed":
            raise RuntimeError("restart_smoke_failed")
        result = {"kind": "passed", "server_version": version,
                          "image": stack["postgres_image"], "commit_rollback_restart": True,
                          "controller":"local-docker-api-1.55",
                          "scope": "database availability smoke, not application ACs"}
    finally:
        controller.cleanup()
    print(json.dumps(result))


if __name__ == "__main__":
    main()
