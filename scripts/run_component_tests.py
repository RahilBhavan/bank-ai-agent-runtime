"""Run unit/protocol components only; no DB skips can become passing evidence."""
from pathlib import Path
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))


def main():
    suite=unittest.TestSuite()
    for directory in ['contracts','unit']:
        suite.addTests(unittest.defaultTestLoader.discover(str(ROOT/'tests'/directory),top_level_dir=str(ROOT/'tests')))
    result=unittest.TextTestRunner(verbosity=2).run(suite)
    if result.skipped or result.testsRun==0 or not result.wasSuccessful():raise SystemExit(1)


if __name__=='__main__':main()
