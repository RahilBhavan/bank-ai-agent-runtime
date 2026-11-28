"""Owned real PostgreSQL integration harness. Always use shared admission.

Only an owned scratch socket directory is mounted. No ports, external network,
credentials or other services are touched. Cleanup is ownership checked.
"""
import json
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
import uuid

from owned_postgres import OwnedPostgres

import psycopg

ROOT=Path(__file__).resolve().parents[1]


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--all',action='store_true',help='run all suites with a real DB and forbid skips')
    parser.add_argument('--evaluate',action='store_true',help='also run synthetic paired diagnostic report')
    args=parser.parse_args()
    nonce=uuid.uuid4().hex
    owned=Path(os.environ.get('BANK_AGENT_SCRATCH') or Path.home()/'scratch/bank-ai-agent-runtime/build-loop').expanduser()/('pg-'+nonce[:8])
    owned.mkdir(mode=0o700,parents=True)
    sockets=owned/'s';sockets.mkdir(mode=0o777);sockets.chmod(0o777)
    stack=json.loads((ROOT/'dev-stack.json').read_text())
    dsn=f'host={sockets} user=postgres dbname=postgres connect_timeout=2'
    result=None
    controller=OwnedPostgres(nonce)
    print(json.dumps({'owned_container':controller.name,'owner_nonce':nonce}),flush=True)
    try:
        controller.create(stack['postgres_image'],str(sockets))
        controller.start()
        for _ in range(100):
            if controller.execute(['cat','/proc/1/comm'])=='postgres':
                try:
                    with psycopg.connect(dsn) as con:
                        version=con.execute('SHOW server_version').fetchone()[0]
                    break
                except psycopg.OperationalError: pass
            time.sleep(0.2)
        else:raise RuntimeError('owned_postgres_not_ready')
        if int(version.split('.')[0])!=stack['postgres_major']:raise RuntimeError('unexpected_postgres_major')
        env={**os.environ,'BANK_AGENT_TEST_DSN':dsn}
        completed=subprocess.run([sys.executable,'scripts/run_database_tests.py',*(['--all'] if args.all else [])],
                                  cwd=ROOT,env=env,check=False)
        if completed.returncode:raise RuntimeError('postgres_integration_failed')
        if args.evaluate:
            if not env.get('BANK_AGENT_REPORT_DIR'):raise RuntimeError('report_directory_required')
            evaluated=subprocess.run([sys.executable,'scripts/run_release_evaluation.py'],cwd=ROOT,env=env,check=False)
            if evaluated.returncode:raise RuntimeError('release_evaluation_failed')
        result={'kind':'passed','server_version':version,'image':stack['postgres_image'],
                'suite':'tests' if args.all else 'tests/integration','actual_postgresql':True,'network':'none','cleanup':'confirmed','controller':'local-docker-api-1.55'}
    finally:
        controller.cleanup(restore_socket=True)
        # This exact invocation's scratch folder only. Socket ownership may require
        # parent removal after Docker closes it; never clean another run's path.
        shutil.rmtree(owned)
    print(json.dumps(result))


if __name__=='__main__':main()
