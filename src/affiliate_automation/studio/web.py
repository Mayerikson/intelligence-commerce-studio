"""Loopback-only owner interface. The local OS account is the trust boundary."""
from __future__ import annotations
import argparse
import json
import os
import secrets
from http.server import HTTPServer, BaseHTTPRequestHandler
from pathlib import Path
from http.cookies import SimpleCookie

from .store import Store
from .service import Studio
from .providers import Settings
from .ui import HTML


class Handler(BaseHTTPRequestHandler):
    timeout=5

    def log_message(self,*args):
        pass

    def send(self,status,body,kind='application/json',cookie=False):
        self.send_response(status)
        self.send_header('Content-Type',kind+'; charset=utf-8')
        self.send_header('Content-Length',str(len(body)))
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Referrer-Policy','no-referrer')
        self.send_header('Content-Security-Policy',"default-src 'none'; script-src 'nonce-"+self.server.nonce+"'; style-src 'unsafe-inline'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
        if cookie:
            self.send_header('Set-Cookie','ics_session='+self.server.session+'; HttpOnly; SameSite=Strict; Path=/')
        self.end_headers()
        self.wfile.write(body)

    def authorized(self):
        try:
            cookie=SimpleCookie(self.headers.get('Cookie',''))
            token=cookie['ics_session'].value
            return secrets.compare_digest(token,self.server.session)
        except (KeyError,ValueError):
            return False

    def local(self):
        return self.headers.get('Host')==self.server.authority

    def do_GET(self):
        if not self.local():
            return self.send(403,b'{}')
        if self.path=='/':
            # No credentials for partners. The owner opens this on the same trusted computer.
            body=HTML.replace('__NONCE__',self.server.nonce).encode('utf-8')
            return self.send(200,body,'text/html',cookie=True)
        if not self.authorized():
            return self.send(403,b'{}')
        if self.path=='/api/state':
            return self.send(200,json.dumps(self.server.studio.state(),ensure_ascii=False).encode())
        return self.send(404,b'{}')

    def do_POST(self):
        if (not self.local() or not self.authorized()
                or self.headers.get('Origin')!='http://'+self.server.authority
                or self.headers.get('X-ICS-Request')!=self.server.nonce
                or self.headers.get('Content-Type')!='application/json'
                or self.path!='/api/action'):
            return self.send(403,b'{}')
        try:
            size=int(self.headers.get('Content-Length','0'))
            if not 0<size<=256000:
                raise ValueError('Tamanho inválido')
            raw=json.loads(self.rfile.read(size))
            if not isinstance(raw,dict) or not isinstance(raw.get('data',{}),dict):
                raise ValueError('Formato inválido')
            op=raw.get('op');data=raw.get('data',{})
            s=self.server.studio
            commands=dict(research_brief=s.research_brief,research_run=s.research_run,
                          research_material=s.research_material,research_review=s.research_review,research_reject=s.research_reject,
                          research_detail=s.research_detail,research_promote=s.research_promote,product=s.product,import_products=s.import_products,offer=s.offer,link=s.link,research=s.research,
                          generate=s.generate,edit_content=s.edit_content,
                          approve_product=s.approve_product,approve_content=s.approve_content,campaign=s.campaign,
                          approve_campaign=s.approve_campaign,preview=s.preview,results=s.results,publication=s.publication)
            if op=='export':
                body=s.export(data['id'])
                return self.send(200,body,'application/zip')
            if op=='backup':
                result=dict(backup=s.store.backup().name)
            elif op=='history':
                result=s.store.history(data['kind'],data['id'])
            elif op in commands:
                result=commands[op](data)
            else:
                raise ValueError('Operação indisponível')
            return self.send(200,json.dumps(result,ensure_ascii=False).encode())
        except (ValueError,KeyError,TypeError,OverflowError,RecursionError):
            # Provider/user input is never reflected in an error or log.
            return self.send(400,json.dumps(dict(error='Operação bloqueada. Confira versão, campos, evidências, permissões e configuração; consulte o manual.'),ensure_ascii=False).encode())
        except Exception:
            return self.send(500,b'{"error":"Falha local. Preserve o banco e confira permissoes e integridade."}')


def server(path,settings=None,port=0):
    http=HTTPServer(('127.0.0.1',port),Handler)
    http.authority='127.0.0.1:'+str(http.server_port)
    http.nonce=secrets.token_urlsafe(24)
    http.session=secrets.token_urlsafe(32)
    try:
        http.studio=Studio(Store(path),settings)
    except Exception:
        http.server_close()
        raise
    return http


def main(argv=None):
    parser=argparse.ArgumentParser(description='ICS local privado — sem publicacao ou contas sociais')
    local=Path(os.getenv('LOCALAPPDATA') or Path.home())/'ICS-Studio'
    parser.add_argument('--db',type=Path,default=local/'studio.sqlite3')
    parser.add_argument('--config',type=Path,help='JSON local sem segredos')
    parser.add_argument('--port',type=int,default=8765)
    args=parser.parse_args(argv)
    os.umask(0o077)
    settings=Settings.load(args.config)
    with server(args.db,settings,args.port) as http:
        print('ICS privado — http://'+http.authority,flush=True)
        print('Somente neste computador. Ctrl+C encerra. Publicação externa desabilitada.',flush=True)
        try:
            http.serve_forever()
        except KeyboardInterrupt:
            pass
        finally:
            http.studio.store.db.close()


if __name__=='__main__':
    main()
