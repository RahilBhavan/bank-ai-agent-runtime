"""Spawned children must not start another database test-discovery run."""
import os
from pathlib import Path
import runpy
import unittest
from unittest.mock import patch


class DatabaseRunnerImportTests(unittest.TestCase):
    def test_spawn_import_does_not_discover_or_require_dsn(self):
        with patch.dict(os.environ,{},clear=True),patch('unittest.defaultTestLoader.discover',side_effect=AssertionError('recursive discovery')):
            namespace=runpy.run_path(str(Path('scripts/run_database_tests.py').resolve()),run_name='__mp_main__')
        self.assertTrue(callable(namespace['main']))
