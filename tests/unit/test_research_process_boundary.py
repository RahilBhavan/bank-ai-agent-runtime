"""Focused spawn/lifetime and route boundary; deliberately no database connection."""
import http.client
import multiprocessing
import os
import unittest
from bank_agent.case_service import Worker
from bank_agent.research_process import research_service_process


class ResearchProcessBoundaryTests(unittest.TestCase):
    def test_spawned_route_denial_and_owned_child_reaped_without_database_access(self):
        before={child.pid for child in multiprocessing.active_children()}
        with research_service_process(dsn='deliberately not a valid database DSN',schema='synthetic',
                worker=Worker('t-a','alice','worker-1','run-1'),token='u'*40,sandbox=True) as port:
            owned=[child for child in multiprocessing.active_children() if child.pid not in before]
            self.assertEqual(len(owned),1)
            pid=owned[0].pid
            self.assertNotEqual(pid,os.getpid());self.assertTrue(owned[0].is_alive())
            con=http.client.HTTPConnection('127.0.0.1',port._port,timeout=2)
            try:
                con.request('POST','/v1/proposals/proposal-1/execute',body='{}',
                    headers={'Authorization':'Bearer '+'u'*40,'Content-Type':'application/json'})
                response=con.getresponse();self.assertEqual(response.status,404);response.read()
            finally:con.close()
        self.assertNotIn(pid,{child.pid for child in multiprocessing.active_children()})
        with self.assertRaises(OSError):port.begin_proposal(None)
