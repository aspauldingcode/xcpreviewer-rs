#!/usr/bin/env python3
"""Compile an owned AppKit fixture and verify capture then parent-EOF shutdown."""
from pathlib import Path
import argparse,json,os,platform,signal,subprocess,sys,tempfile,time
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'packages/canvas-dev'))
from live_host import NativeHost
from server import native_controller

def run(args,timeout=30):
    process=subprocess.Popen(args,stdout=subprocess.PIPE,stderr=subprocess.PIPE,start_new_session=True)
    try:out,err=process.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        try:os.killpg(process.pid,signal.SIGKILL)
        except ProcessLookupError:pass
        process.communicate(timeout=3);raise
    if process.returncode:raise RuntimeError(err.decode(errors='replace')[-3000:])
    return out.decode().strip()
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
with native_controller(),tempfile.TemporaryDirectory(prefix='libre-host-eof-') as directory:
    root=Path(directory);sdk=run(['xcrun','--sdk','macosx','--show-sdk-path'],10);version=run(['xcrun','--sdk','macosx','--show-sdk-version'],10)
    if int(version.split('.')[0])<27:raise RuntimeError('SDK27+ required')
    source=root/'Host.swift';template=(ROOT/'packages/canvas-dev/LiveHost.swift.template').read_text()
    source.write_text(template.replace('__PREVIEW_CONTENT__','Text("Owned EOF fixture")').replace('__APPEARANCE__','.aqua'))
    executable=root/'host';target=platform.machine()+'-apple-macos27.0'
    run(['xcrun','swiftc','-parse-as-library','-swift-version','6','-target',target,'-sdk',sdk,str(source),'-o',str(executable)])
    host=NativeHost(executable,root/'transport',64,64,2)
    try:
        receipt,data=host.request('capture');assert receipt['native_backing_width']>=128 and receipt['native_backing_height']>=128
    finally:
        start=time.monotonic();host.close();elapsed=time.monotonic()-start
    assert host.process.returncode==0,host.process.returncode
    assert host.process.stdin.closed and host.process.stdout.closed and host.stderr.closed
    assert not host.work.exists()
    result={'classification':'actual owned public AppKit fixture capture -> parent stdin EOF -> normal exit and transport cleanup','target':target,'sdk':version,'native_backing':[receipt['native_backing_width'],receipt['native_backing_height']],'capture_bytes':len(data),'exit_code':host.process.returncode,'close_seconds':elapsed,'pipes_closed':True,'transport_directory_removed':True,'long_session_beyond_one_hour_exercised':False,'private_resource_parity_claimed':False}
a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
