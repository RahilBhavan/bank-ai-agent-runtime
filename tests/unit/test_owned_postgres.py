"""Host-controller protocol checks; these do not prove PostgreSQL behavior."""
from bank_agent.scratch import scratch_root
import unittest
from unittest.mock import Mock
from scripts.owned_postgres import OwnedPostgres, DockerError, decode_stream


class OwnedPostgresTests(unittest.TestCase):
    def controller(self):
        api=Mock()
        pg=OwnedPostgres('a'*32, api=api)
        return pg,api

    def test_foreign_owner_prevents_start_and_cleanup(self):
        for operation in ('start','cleanup'):
            pg,api=self.controller()
            api.request.return_value={'Config':{'Labels':{'owner':'foreign','project':'bank-ai-agent-runtime'}}}
            with self.assertRaisesRegex(DockerError,'ownership'):
                getattr(pg,operation)()
            self.assertEqual(api.request.call_count,1)

    def test_missing_container_cleanup_is_confirmed(self):
        pg,api=self.controller()
        api.request.return_value=None
        pg.cleanup()
        self.assertEqual(api.request.call_count,1)

    def test_create_is_pinned_isolated_and_owned(self):
        pg,api=self.controller()
        image='postgres@sha256:'+'b'*64
        api.request.side_effect=[{'Id':'sha256:cached'},{'Id':'owned'}]
        pg.create(image,str(scratch_root()/'pg-aaaaaaaa/s'))
        body=api.request.call_args.kwargs['body']
        self.assertEqual(body['Image'],image)
        self.assertEqual(body['Labels']['owner'],'a'*32)
        host=body['HostConfig']
        self.assertEqual((host['NetworkMode'],host['Memory'],host['NanoCpus'],host['PidsLimit']),('none',512*1024**2,500000000,128))
        self.assertEqual(host['Mounts'][0]['Target'],'/var/run/postgresql')
        self.assertNotIn('PortBindings',host)

    def test_rejects_unpinned_image_or_foreign_socket_without_requests(self):
        for image,path in [('postgres:latest',None),('postgres@sha256:'+'b'*64,'/tmp/s')]:
            pg,api=self.controller()
            with self.assertRaises(DockerError):pg.create(image,path)
            api.request.assert_not_called()

    def test_stream_checks_truncation_stderr_and_type(self):
        frame=lambda kind,data:bytes([kind,0,0,0])+len(data).to_bytes(4,'big')+data
        self.assertEqual(decode_stream(frame(1,b'postgres\n')),'postgres')
        for data in (b'bad',frame(2,b'failure'),frame(3,b'x'),frame(1,b'x')[:-1]):
            with self.assertRaises(DockerError):decode_stream(data)

    def test_exec_requires_owned_container_and_zero_exit(self):
        pg,api=self.controller()
        api.request.side_effect=[{'Config':{'Labels':{'owner':'a'*32,'project':'bank-ai-agent-runtime'}}},{'Id':'exec-id'},b'',{'Running':False,'ExitCode':1}]
        with self.assertRaisesRegex(DockerError,'exec_failed'):pg.execute(['false'])

    def test_nonce_is_restricted(self):
        for nonce in ('','../other','a'*31,'z'*32):
            with self.assertRaises(DockerError):OwnedPostgres(nonce)

    def test_cleanup_verifies_removal_and_restores_only_owned_mount(self):
        pg,api=self.controller()
        owned={'Config':{'Labels':{'owner':'a'*32,'project':'bank-ai-agent-runtime'}}}
        api.request.side_effect=[owned,None,None,None]
        pg.cleanup()
        methods=[call.args[0] for call in api.request.call_args_list]
        self.assertEqual(methods,['GET','POST','DELETE','GET'])
        self.assertTrue(api.request.call_args_list[2].args[1].endswith('?v=true'))

    def test_http_failure_and_oversize_fail_closed(self):
        from unittest.mock import patch
        from scripts.owned_postgres import LocalDocker
        for status,data in [(500,b'private error'),(200,b'x'*(2*1024**2+1))]:
            with patch('scripts.owned_postgres.socket.socket'),patch('scripts.owned_postgres.http.client.HTTPConnection') as connection:
                response=connection.return_value.getresponse.return_value
                response.status=status;response.read.return_value=data
                with self.assertRaises(DockerError) as raised:LocalDocker().request('GET','/version')
                self.assertNotIn('private',str(raised.exception))
                connection.return_value.close.assert_called_once()

    def test_only_explicit_404_can_mean_absent(self):
        from unittest.mock import patch
        from scripts.owned_postgres import LocalDocker
        with patch('scripts.owned_postgres.socket.socket'),patch('scripts.owned_postgres.http.client.HTTPConnection') as connection:
            response=connection.return_value.getresponse.return_value
            response.status=404;response.read.return_value=b'{}'
            self.assertIsNone(LocalDocker().request('GET','/containers/owned/json',missing_ok=True))
            with self.assertRaises(DockerError):LocalDocker().request('GET','/images/pinned/json')
