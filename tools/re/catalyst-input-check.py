#!/usr/bin/env python3
"""Original real-runtime test: no phone, Simulator or user project edits."""
import urllib.request,urllib.error,json,hashlib,plistlib,time,argparse
from pathlib import Path
from PIL import Image
parser=argparse.ArgumentParser(description='Native AX activation controls; disposable unmodified original Tasks demo only')
parser.add_argument('--port',type=int,required=True);parser.add_argument('--output',type=Path,required=True)
args=parser.parse_args();base='http://127.0.0.1:'+str(args.port)
out=Path.home()/'.cache/libre-canvas/catalyst-input-controls'/str(args.port);out.mkdir(parents=True,exist_ok=True);trace=[]
def session():return json.load(urllib.request.urlopen(base+'/api/session',timeout=3))
def post(path,value,expected=200):
 req=urllib.request.Request(base+path,data=json.dumps(value).encode(),headers={'Origin':base,'Content-Type':'application/json','X-Canvas-Token':session()['token']})
 try:r=urllib.request.urlopen(req,timeout=15)
 except urllib.error.HTTPError as e:r=e
 data=json.load(r);assert r.status==expected,(r.status,data);return data
def read(s,name):
 data=urllib.request.urlopen(base+'/artifact/'+s['frame']['sha256'],timeout=3).read();b=plistlib.loads(data)['bitmapDescription'];Image.frombytes('RGBA',(b['width'],b['height']),b['data'],'raw','BGRA').save(out/(name+'.png'));return hashlib.sha256(b['data']).hexdigest()
s=session();fixture=Path(__file__).resolve().parents[2]/'examples/canvas-demos/IOSTasks.swift'
assert s['source_sha256']==hashlib.sha256(fixture.read_bytes()).hexdigest(),'Use an unmodified disposable Tasks fixture'
assert s['platform']=='catalyst' and s['frame'].get('input_mode')=='catalyst-accessibility'
identity=s['frame']['live_host_id'];generation=s['generation'];source=s['source_sha256'];post('/api/input',dict(live_host_id=identity,x=358,y=62));time.sleep(.5);s=session();post('/api/capture-current',dict(live_host_id=identity,expected_frame_sha256=s['frame']['sha256']));s=session();initial=read(s,'initial')
for name,x,y in [('task1',100,355),('task2',100,410),('reset',358,62)]:
 r=post('/api/input',dict(live_host_id=identity,x=x,y=y));v=session();assert r['events']==['AXPress'];assert v['generation']==generation and v['frame']['live_host_id']==identity and v['source_sha256']==source
 pixels=read(v,name);trace.append(dict(name=name,events=r['events'],sequence=r['event_sequence'],revision=v['revision'],pixels=pixels))
 if name=='task1':assert pixels!=initial
before=session()
for name,x,y,host,code in [('blank',10,800,identity,400),('outside',-1,10,identity,400),('stale',100,355,'stale',409)]:
 r=post('/api/input',dict(live_host_id=host,x=x,y=y),code);after=session();assert after['frame']==before['frame'] and after['revision']==before['revision'];trace.append(dict(name=name,status=code,frame_retained=True))
# No pointer hover is injected; after native animations settle, compare complete bitmap.
time.sleep(.5);v=session();post('/api/capture-current',dict(live_host_id=identity,expected_frame_sha256=v['frame']['sha256']));v=session();final=read(v,'restored');assert final==initial,('full native bitmap did not restore',initial,final)
result=dict(classification='actual local public AXPress -> persistent UIKit SwiftUI state -> native pixels',trace=trace,identity_preserved=True,generation_preserved=True,source_preserved=True,restored_full_native_pixels=True,phone_used=False,simulator_used=False)
result['color_scheme']=v['frame']['color_scheme'];result['target']=v['frame']['deployment_target'];result['sdk']=v['frame']['sdk_version'];args.output.parent.mkdir(parents=True,exist_ok=True)
args.output.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
