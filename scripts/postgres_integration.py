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

import psycopg

ROOT=Path(__file__).resolve().parents[1]


def run(*args):
    return subprocess.run(args,check=True,capture_output=True,text=True,timeout=90).stdout.strip()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--all',action='store_true',help='run all suites with a real DB and forbid skips')
    args=parser.parse_args()
    nonce=uuid.uuid4().hex
    name='bank-agent-integration-'+nonce[:12]
    owned=Path.home()/'scratch/bank-ai-agent-runtime/build-loop'/('pg-'+nonce[:8])
    owned.mkdir(mode=0o700)
    sockets=owned/'s';sockets.mkdir(mode=0o777);sockets.chmod(0o777)
    stack=json.loads((ROOT/'dev-stack.json').read_text())
    dsn=f'host={sockets} user=postgres dbname=postgres connect_timeout=2'
    result=None
    try:
        run('docker','run','--detach','--pull=never','--name',name,
            '--label','project=bank-ai-agent-runtime','--label','owner='+nonce,
            '--network','none','--memory','512m','--cpus','0.5','--pids-limit','128',
            '--shm-size','32m','--mount',f'type=bind,src={sockets},dst=/var/run/postgresql',
            '-e','POSTGRES_HOST_AUTH_METHOD=trust',stack['postgres_image'],
            'postgres','-c','listen_addresses=','-c','unix_socket_permissions=0777')
        for _ in range(100):
            if run('docker','exec',name,'cat','/proc/1/comm')=='postgres':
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
        result={'kind':'passed','server_version':version,'image':stack['postgres_image'],
                'suite':'tests' if args.all else 'tests/integration','actual_postgresql':True,'network':'none','cleanup':'confirmed'}
    finally:
        inspect=subprocess.run(['docker','inspect','--format','{{index .Config.Labels "owner"}}',name],
                               capture_output=True,text=True,timeout=15)
        if inspect.returncode==0:
            if inspect.stdout.strip()!=nonce:raise RuntimeError('container_ownership_mismatch')
            # Entrypoint chowns/chmods the bind mount (including sticky bit).
            # Restore ownership on THIS run's mount before removing its container.
            run('docker','exec','--user','0',name,'chown','-R',f'{os.getuid()}:{os.getgid()}', '/var/run/postgresql')
            run('docker','exec','--user','0',name,'chmod','0777','/var/run/postgresql')
            run('docker','stop','--time','10',name)
            run('docker','rm','--volumes',name)
        elif 'No such' not in inspect.stderr:raise RuntimeError('container_cleanup_unconfirmed')
        # This exact invocation's scratch folder only. Socket ownership may require
        # parent removal after Docker closes it; never clean another run's path.
        shutil.rmtree(owned)
    print(json.dumps(result))


if __name__=='__main__':main()
