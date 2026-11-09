"""Real database tests must execute, never pass through skipped checks."""
import os
from pathlib import Path
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]


def main():
    sys.path.insert(0,str(ROOT))
    if not os.environ.get('BANK_AGENT_TEST_DSN'):
        raise SystemExit('BANK_AGENT_TEST_DSN required; use gated postgres_integration.py')
    if sys.argv[1:] not in ([],['--all']):raise SystemExit('unknown arguments')
    start=ROOT/'tests' if sys.argv[1:]==['--all'] else ROOT/'tests/integration'
    suite=unittest.defaultTestLoader.discover(str(start))
    result=unittest.TextTestRunner(verbosity=2).run(suite)
    if result.skipped or result.testsRun==0 or not result.wasSuccessful():raise SystemExit(1)


if __name__=='__main__':main()
