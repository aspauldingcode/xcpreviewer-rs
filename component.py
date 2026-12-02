#!/usr/bin/env python3
"""Preview one original source-bound Swift WASM component. This is not SwiftUI app support."""
import argparse,json,os,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent/'packages/canvas-dev'))
from component_session import ComponentSession,compiler
import server
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('--work-dir',required=True,type=Path);p.add_argument('--port',type=int,default=0)
    p.add_argument('--view-library',action='store_true',help='Compile original LibreUI result-builder subset (not Apple SwiftUI)')
    p.add_argument('--listen',choices=['127.0.0.1','0.0.0.0'],default='127.0.0.1',help='Wildcard is for an explicitly loopback-published Linux container; HTTP Host/Origin remain loopback')
    for key in ['swiftc','clang','wasm-ld','node']:p.add_argument('--'+key)
    a=p.parse_args();selected=compiler.tools(a.swiftc,a.clang,a.wasm_ld,a.node)
    session=ComponentSession(a.source,a.work_dir,selected,view_library=a.view_library);http=server.make_server(session,a.port,listen=a.listen)
    class Handler(server.Handler):
        def do_POST(self):
            if self.path in ['/api/input','/api/capture-current','/api/recapture']:self.reply(403,dict(error='No native runtime in source-bound WASM component'));return
            super().do_POST()
    http.RequestHandlerClass=Handler;session.start()
    print(json.dumps(dict(url='http://'+http.authority,pid=os.getpid(),source=str(session.source),scope='original Swift component ABI, not SwiftUI')),flush=True)
    try:http.serve_forever()
    except KeyboardInterrupt:pass
    finally:http.server_close();session.close()
if __name__=='__main__':main()
