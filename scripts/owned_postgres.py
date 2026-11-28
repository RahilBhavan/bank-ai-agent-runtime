"""Narrow trusted host controller for this project's isolated PostgreSQL tests.

No pull, network, generic container selection, credential discovery or socket
mount into evaluated code. Requires the locally observed Docker API 1.55.
"""
import http.client
import json
import os
from pathlib import Path
import re
import socket
from urllib.parse import quote


class DockerError(RuntimeError):
    pass


class LocalDocker:
    def request(self, method, path, *, body=None, missing_ok=False, raw=False):
        connection=http.client.HTTPConnection('localhost',timeout=20)
        stream=socket.socket(socket.AF_UNIX,socket.SOCK_STREAM)
        stream.settimeout(20)
        try:
            stream.connect('/var/run/docker.sock')
            connection.sock=stream
            payload=None if body is None else json.dumps(body).encode()
            connection.request(method,'/v1.55'+path,body=payload,
                               headers={'Content-Type':'application/json','Connection':'close'})
            response=connection.getresponse()
            data=response.read(2*1024**2+1)
            if len(data)>2*1024**2:raise DockerError('docker_response_limit')
            if response.status==404 and missing_ok:return None
            if response.status not in (200,201,204):
                raise DockerError('docker_http_'+str(response.status))
            if raw:return data
            return json.loads(data) if data else None
        except (OSError,ValueError,http.client.HTTPException) as exc:
            raise DockerError('docker_protocol_failure') from exc
        finally:
            connection.close()
            stream.close()


def decode_stream(data):
    output=[]
    while data:
        if len(data)<8 or data[0] not in (1,2) or data[1:4]!=b'\0\0\0':
            raise DockerError('docker_invalid_stream')
        size=int.from_bytes(data[4:8],'big')
        if size>len(data)-8:raise DockerError('docker_truncated_stream')
        if data[0]==2 and size:raise DockerError('docker_exec_stderr')
        output.append(data[8:8+size])
        data=data[8+size:]
    try:return b''.join(output).decode('utf-8').strip()
    except UnicodeError as exc:raise DockerError('docker_invalid_utf8') from exc


class OwnedPostgres:
    def __init__(self,nonce,*,api=None):
        if not re.fullmatch('[a-f0-9]{32}',nonce):raise DockerError('invalid_owner_nonce')
        self.nonce=nonce
        self.name='bank-agent-integration-'+nonce[:12]
        self.path='/containers/'+self.name
        self.api=api if api is not None else LocalDocker()

    def inspect(self):
        result=self.api.request('GET',self.path+'/json',missing_ok=True)
        if result is not None:
            labels=result.get('Config',{}).get('Labels') or {}
            if labels.get('owner')!=self.nonce or labels.get('project')!='bank-ai-agent-runtime':
                raise DockerError('container_ownership_mismatch')
        return result

    def create(self,image,sockets=None):
        if not re.fullmatch('postgres@sha256:[a-f0-9]{64}',image):raise DockerError('unpinned_image')
        host={'NetworkMode':'none','Memory':512*1024**2,'NanoCpus':500000000,
              'PidsLimit':128,'ShmSize':32*1024**2}
        if sockets is not None:
            expected=Path(os.environ.get('BANK_AGENT_SCRATCH') or Path.home()/'scratch/bank-ai-agent-runtime/build-loop').expanduser()/('pg-'+self.nonce[:8])/'s'
            if Path(sockets)!=expected or Path(sockets).resolve()!=expected:
                raise DockerError('foreign_socket_path')
            host['Mounts']=[{'Type':'bind','Source':str(sockets),'Target':'/var/run/postgresql'}]
        # Inspect only: never acquire an image implicitly.
        self.api.request('GET','/images/'+quote(image,safe='')+'/json')
        self.api.request('POST','/containers/create?name='+self.name,body={
            'Image':image,'Labels':{'project':'bank-ai-agent-runtime','owner':self.nonce},
            'Env':['POSTGRES_HOST_AUTH_METHOD=trust'],
            'Cmd':['postgres','-c','listen_addresses=','-c','unix_socket_permissions=0777'],
            'HostConfig':host})

    def start(self):
        if self.inspect() is None:raise DockerError('owned_container_missing')
        self.api.request('POST',self.path+'/start')

    def execute(self,command,*,root=False):
        if self.inspect() is None:raise DockerError('owned_container_missing')
        created=self.api.request('POST',self.path+'/exec',body={
            'AttachStdout':True,'AttachStderr':True,'Tty':False,
            'Cmd':command,'User':'0' if root else ''})
        identifier=created.get('Id','')
        if not re.fullmatch('[a-zA-Z0-9-]+',identifier):raise DockerError('invalid_exec_id')
        path='/exec/'+identifier
        output=self.api.request('POST',path+'/start',body={'Detach':False,'Tty':False},raw=True)
        result=self.api.request('GET',path+'/json')
        if result.get('Running') is not False or result.get('ExitCode')!=0:
            raise DockerError('docker_exec_failed')
        return decode_stream(output)

    def restart(self):
        if self.inspect() is None:raise DockerError('owned_container_missing')
        self.api.request('POST',self.path+'/restart?t=10')

    def cleanup(self,*,restore_socket=False):
        if self.inspect() is None:return
        if restore_socket:
            self.execute(['chown','-R',f'{os.getuid()}:{os.getgid()}','/var/run/postgresql'],root=True)
            self.execute(['chmod','0777','/var/run/postgresql'],root=True)
        self.api.request('POST',self.path+'/stop?t=10')
        self.api.request('DELETE',self.path+'?v=true')
        if self.inspect() is not None:raise DockerError('container_cleanup_unconfirmed')
