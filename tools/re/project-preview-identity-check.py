#!/usr/bin/env python3
"""Read-only original/owned-project identity and accepted native frame check.

Does not launch a producer, mutate sources, send input or qualify browser pixels.
"""
import argparse,hashlib,json,plistlib,sys,urllib.parse,urllib.request
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'packages/canvas-dev'))
from project import resolve_source


def digest(data):return hashlib.sha256(data).hexdigest()


def project_files(path,factory):
    source,extras,metadata=resolve_source(path,factory)
    root=path.resolve().parent
    files=[Path(metadata['manifest']),source,*extras]
    records={str(file.relative_to(root)):dict(sha256=digest(file.read_bytes()),size=file.stat().st_size) for file in files}
    return source,metadata,records


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ['original-project','owned-project','baseline','output']:p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--factory',required=True);p.add_argument('--url',required=True);a=p.parse_args()
    url=urllib.parse.urlsplit(a.url)
    if url.scheme!='http' or url.hostname!='127.0.0.1' or url.username or url.password or url.path not in ['','/'] or url.query or url.fragment:raise ValueError('Use an explicit local HTTP preview origin')
    _,original,original_files=project_files(a.original_project,a.factory);source,owned,owned_files=project_files(a.owned_project,a.factory)
    frozen=json.loads(a.baseline.read_text());expected={r['relative']:dict(sha256=r['sha256'],size=r['size']) for r in frozen['files']}
    assert original_files==owned_files==expected,'Source or manifest changed since the owned-copy baseline; do not overwrite it'
    assert original['swift_version']==owned['swift_version']==frozen['swift_version']
    assert original.get('default_isolation')==owned.get('default_isolation')==frozen.get('default_isolation')
    value=json.load(urllib.request.urlopen(a.url.rstrip('/')+'/api/session',timeout=4));frame=value['frame']
    assert value['state']=='ready' and value['execution']['backend']=='catalyst-uikit'
    assert frame['factory']==a.factory and frame['source_sha256']==value['source_sha256']==digest(source.read_bytes())
    assert int(frame['sdk_version'].split('.')[0])>=27 and '-ios27.0-macabi' in frame['deployment_target']
    data=urllib.request.urlopen(a.url.rstrip('/')+'/artifact/'+frame['sha256'],timeout=4).read();assert digest(data)==frame['sha256']
    bitmap=plistlib.loads(data)['bitmapDescription'];assert [bitmap['width'],bitmap['height']]==[frame['width']*frame['scale'],frame['height']*frame['scale']]
    assert len(bitmap['data'])==bitmap['width']*bitmap['height']*4
    assert project_files(a.original_project,a.factory)[2]==original_files,'Original changed during observation'
    result=dict(classification='read-only frozen project-copy identity + accepted native producer receipt/bitmap validation',source_and_manifest_unchanged=True,selected_files=original_files,factory=a.factory,swift_version=original['swift_version'],default_isolation=original.get('default_isolation'),frame={k:frame.get(k) for k in ['source_sha256','sha256','factory','deployment_target','sdk_version','scale','color_scheme','runtime_idiom','safe_area_top','safe_area_bottom','app_entry_attributes_removed','preview_blocks_removed']},native_extent=[bitmap['width'],bitmap['height']],native_pixels_sha256=digest(bitmap['data']),generation=value['generation'],revision=value['revision'],input_event_sequence=frame.get('input_event_sequence'),project_build_scope=original['scope'],producer_launched_by_this_check=False,browser_exercised_by_this_check=False,phone_used=False,simulator_used=False)
    a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))


if __name__=='__main__':main()
