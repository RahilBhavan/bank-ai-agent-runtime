"""Private one-request HTTP child; stdin contains ephemeral trusted config.

No access logs, redirects, proxy environment, retries or model tools here.
The parent enforces the overall deadline and reaps this process.
"""
import base64
import json
import re
import socket
import sys
import urllib.error
import urllib.request


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):return None


def main():
    status=0;request_id='';body=b''
    try:
        raw=sys.stdin.buffer.read(131073)
        if len(raw)>131072:raise ValueError()
        config=json.loads(raw);payload=base64.b64decode(config['body'],validate=True)
        if len(payload)>65536:raise ValueError()
        headers={'Content-Type':'application/json'}
        if config['token'] is not None:headers['Authorization']='Bearer '+config['token']
        request=urllib.request.Request(config['endpoint'],data=payload,headers=headers,method='POST')
        opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect())
        try:response=opener.open(request,timeout=config['timeout'])
        except urllib.error.HTTPError as exc:response=exc
        with response:
            status=response.code
            rid=response.headers.get('x-request-id','')
            request_id=rid if re.fullmatch('[A-Za-z0-9_-]{1,128}',rid) else ''
            body=response.read(65537)
            if len(body)>65536:status=-2;body=b''
    except (TimeoutError,socket.timeout):status=-1
    except urllib.error.URLError as exc:
        status=-1 if isinstance(exc.reason,TimeoutError) else 0
    except Exception:
        status=0  # Child emits only typed status; no credential/body exception text.
    sys.stdout.buffer.write(str(status).encode()+b'\n'+request_id.encode('ascii')+b'\n'+body)


if __name__=='__main__':main()
