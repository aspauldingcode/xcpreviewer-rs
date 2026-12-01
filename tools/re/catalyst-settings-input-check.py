#!/usr/bin/env python3
"""Actual native toggle controls; use an unmodified disposable Settings fixture only."""
import argparse,hashlib,json,plistlib,time,tempfile,urllib.error,urllib.request
from pathlib import Path
from PIL import Image
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--port',type=int,required=True);p.add_argument('--output',type=Path,required=True);args=p.parse_args()
base='http://127.0.0.1:'+str(args.port);root=Path.home()/'.cache/libre-canvas/catalyst-settings-controls'/str(args.port);root.mkdir(parents=True,exist_ok=True);private=Path(tempfile.mkdtemp(prefix='run-',dir=root))
def session():return json.load(urllib.request.urlopen(base+'/api/session',timeout=3))
def post(route,value,status=200):
    request=urllib.request.Request(base+route,data=json.dumps(value).encode(),headers={'Origin':base,'Content-Type':'application/json','X-Canvas-Token':session()['token']})
    try:response=urllib.request.urlopen(request,timeout=15)
    except urllib.error.HTTPError as error:response=error
    result=json.load(response);assert response.status==status,(response.status,result);return result

def pixels(value,name):
    blob=urllib.request.urlopen(base+'/artifact/'+value['frame']['sha256'],timeout=3).read();bitmap=plistlib.loads(blob)['bitmapDescription']
    assert (bitmap['width'],bitmap['height'])==(780,1688)
    image=Image.frombytes('RGBA',(bitmap['width'],bitmap['height']),bitmap['data'],'raw','BGRA');image.save(private/(name+'.png'))
    return bitmap['data'],image

def digest(data):return hashlib.sha256(data).hexdigest()

first=session();fixture=Path(__file__).resolve().parents[2]/'examples/canvas-demos/IOSSettings.swift'
assert first['source_sha256']==digest(fixture.read_bytes()),'Requires an unchanged disposable Settings fixture'
assert first['platform']=='catalyst' and first['frame'].get('input_mode')=='catalyst-accessibility'
results=[]
try:
    for scheme in ['light','dark']:
        before=session();old=before['frame']['live_host_id']
        desired=dict(before['config'],appearance=scheme,color_scheme=scheme,scale=2);needs_build=desired!=before['config']
        post('/api/environment',desired)
        deadline=time.monotonic()+40
        while time.monotonic()<deadline:
            value=session()
            if value['state']=='error':raise RuntimeError(value['error'])
            if value['state']=='ready' and value['frame']['color_scheme']==scheme and (not needs_build or value['generation']>before['generation']):break
            time.sleep(.25)
        else:raise TimeoutError('Native appearance build deadline')
        identity=value['frame']['live_host_id'];generation=value['generation'];source=value['source_sha256']
        # Blank activation is a failure control and establishes the same focus restoration path.
        post('/api/input',dict(live_host_id=identity,x=10,y=800),400)
        value=session();post('/api/capture-current',dict(live_host_id=identity,expected_frame_sha256=value['frame']['sha256']))
        baseline,image=pixels(session(),scheme+'-baseline');trace=[];sequence=-1
        for name,x,y,region in [('notifications',330,350,(580,650,730,750)),('offline',330,405,(580,760,730,860))]:
            initial=session();action=post('/api/input',dict(live_host_id=identity,x=x,y=y));changed=session();data,view=pixels(changed,scheme+'-'+name+'-changed')
            assert action['events']==['AXPress'] and action['event_sequence']>sequence
            sequence=action['event_sequence'];assert data!=baseline
            assert view.crop(region).tobytes()!=image.crop(region).tobytes(),'Toggle region did not change'
            assert changed['frame']['live_host_id']==identity and changed['generation']==generation and changed['source_sha256']==source
            post('/api/input',dict(live_host_id=identity,x=x,y=y));restored=session();data,_=pixels(restored,scheme+'-'+name+'-restored')
            immediate=digest(data);settling=[]
            for sample in range(4):
                if data==baseline:break
                time.sleep(.15);current=session();capture=post('/api/capture-current',dict(live_host_id=identity,expected_frame_sha256=current['frame']['sha256']))
                assert capture['events']==[] and capture['event_sequence']==sequence+1
                restored=session();data,_=pixels(restored,scheme+'-'+name+'-settle-'+str(sample))
                settling.append({'events':capture['events'],'pixels':digest(data),'revision':restored['revision']})
            trace.append({'immediate_restored_pixels':immediate,'settling_captures':settling,'control':name,'events':action['events'],'changed_revision':changed['revision'],'restored_revision':restored['revision'],'region_changed':True,'full_native_restoration':data==baseline,'baseline_pixels':digest(baseline),'restored_pixels':digest(data)})
            assert data==baseline,('Complete bitmap did not restore',scheme,name,digest(baseline),digest(data))
        before=session();post('/api/input',dict(live_host_id=identity,x=200,y=498),400);after=session()
        assert before['revision']==after['revision'] and before['frame']==after['frame'],'Unsupported slider click changed accepted frame'
        results.append({'scheme':scheme,'target':after['frame']['deployment_target'],'sdk':after['frame']['sdk_version'],'extent':[780,1688],'trace':trace,'same_host_source_generation':True,'slider_rejected_frame_retained':True,'appearance_replaced_host':old!=identity})
except Exception as error:
    from PIL import ImageChops
    diagnostics={}
    if 'baseline' in globals() and 'data' in globals() and len(baseline)==len(data):
        changed=[abs(a-b) for a,b in zip(baseline,data)]
        before=Image.frombytes('RGBA',(780,1688),baseline,'raw','BGRA');after=Image.frombytes('RGBA',(780,1688),data,'raw','BGRA')
        diagnostics={'changed_channels':sum(d!=0 for d in changed),'max_channel_delta':max(changed),'difference_bounds':ImageChops.difference(before,after).convert('RGB').getbbox()}
    output={'classification':'actual native Settings contract failure; gate not relaxed','completed_schemes':results,'scheme':scheme,'partial_trace':trace if 'trace' in globals() else [],'failure':str(error),'pixel_diagnostics':diagnostics,'phone_used':False,'simulator_used':False,'source_modified':False}
    args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(output,indent=2)+'\n');raise
output={'classification':'actual owned Catalyst UIKit/SwiftUI AXPress toggle state and native bitmap controls','results':results,'phone_used':False,'simulator_used':False,'source_modified':False,'browser_input_exercised':False}
args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(output,indent=2)+'\n');print(json.dumps(output))
