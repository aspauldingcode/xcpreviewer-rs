#!/usr/bin/env python3
"""Real Swift module/result-builder WASM and source-watch failure controls; no native oracle."""
import argparse,hashlib,json,os,platform,re,sys,tempfile,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'packages/canvas-dev'))
from component_session import ComponentSession,compiler
from portable_toolchain import run_tool
def redact(diagnostic,root,selected):
 text=diagnostic.replace(str(root),'<fixture>').replace(str(ROOT),'<repository>')
 for key,path in selected.items():text=text.replace(path,'<tool:'+key+'>')
 return re.sub(r'/[^\s:]*canvas-swift-source-[^/\s:]+','<build>',text).replace(str(Path.home()),'<home>')

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',required=True,type=Path);p.add_argument('--require-linux',action='store_true');p.add_argument('--fixture',choices=['composition','optional','opacity','rounded','measurement','hstack','vstack','environment','semantic'],default='composition')
 for key in ['swiftc','clang','wasm-ld','node']:p.add_argument('--'+key)
 a=p.parse_args()
 if a.require_linux and platform.system()!='Linux':raise ValueError('Actual Linux host required')
 report=dict(host_system=platform.system(),fixture=a.fixture,swiftui_qualified=False,browser_tested=False,native_oracle_tested=False,controls=[])
 try:
  selected=compiler.tools(a.swiftc,a.clang,a.wasm_ld,a.node);paths=dict(composition='examples/wasm-composition/Composition.swift',optional='examples/wasm-optional/Optional.swift',opacity='examples/wasm-opacity/Opacity.swift',rounded='examples/wasm-rounded/Rounded.swift',measurement='examples/wasm-measurement/Measurement.swift',hstack='examples/wasm-hstack/HStack.swift',vstack='examples/wasm-vstack/VStack.swift',environment='examples/wasm-environment/Environment.swift',semantic='examples/wasm-semantic/Semantic.swift');source=(ROOT/paths[a.fixture]).read_bytes()
  if a.fixture=='environment':
   probe=b'private struct TraitProbe { var dark: Bool }\nprivate func readTrait(_ dark: Bool) -> Bool { let values=TraitProbe(dark:dark); let path=\\TraitProbe.dark; return values[keyPath:path] }\n'+(ROOT/'packages/wasm-input-core/Input.swift').read_bytes().replace(b'inside && value == 1',b'inside && readTrait(value == 1)')
   try:
    _,qualification=compiler.build(probe,selected);report['key_path_probe']=dict(state='compiled-and-admitted',source_sha256=hashlib.sha256(probe).hexdigest(),scope='single original key-path probe only, not general Environment support')
   except RuntimeError as error:
    diagnostic=str(error)
    if 'key path' not in diagnostic.lower() or 'embedded' not in diagnostic.lower():raise
    report['key_path_probe']=dict(state='compiler-rejected',source_sha256=hashlib.sha256(probe).hexdigest(),bounded_diagnostic_sha256=hashlib.sha256(diagnostic.encode()).hexdigest(),bounded_diagnostic_redacted=redact(diagnostic,ROOT,selected),scope='Selected Embedded compiler rejects native key-path syntax; explicit original typed selector used instead')
  data,receipt=compiler.build(source,selected,view_library=True)
  with tempfile.TemporaryDirectory(prefix='wasm-composition-check-') as name:
   root=Path(name);module=root/'input.wasm';module.write_bytes(data)
   env=dict(os.environ,PATH='/nonexistent');env.pop('SDKROOT',None);env.pop('DEVELOPER_DIR',None)
   runner=ROOT/('examples/wasm-environment/check.mjs' if a.fixture=='environment' else 'examples/wasm-semantic/check.mjs' if a.fixture=='semantic' else 'examples/wasm-composition/check.mjs')
   execution=json.loads(run_tool([selected['node'],str(runner),str(module),*([a.fixture] if a.fixture in ['opacity','rounded','measurement','hstack','vstack'] else [])],timeout=10,limit=1024*1024,env=env))
   if a.fixture=='optional':execution['scope']='Actual original LibreUI buildOptional some/nil, empty ZStack and three-child builder; not SwiftUI framework/native layout parity'
   if a.fixture=='opacity':execution['scope']='Actual original LibreUI opacity0/0.5/1, nested group alpha and partial-over-partial source-over; not native SwiftUI compositor parity'
   if a.fixture=='rounded':execution['scope']='Actual original LibreUI circular pixel-center RoundedRectangle.fill, runtime radius6/0 and radius12 clamped4; not native antialias/layout/device parity'
   if a.fixture=='measurement':execution['scope']='Actual original LibreUI sizeThatFits fixed/padding/stack/optional proposals driving background geometry; not general SwiftUI layout negotiation parity'
   if a.fixture=='hstack':execution['scope']='Actual original two-child HStack equal-offer stable fitting, centered placement and absent-child full proposal; not general native SwiftUI distribution parity'
   if a.fixture=='vstack':execution['scope']='Actual original shared-axis VStack containing HStack, fixed cross-size reporting and two-level absent-child full reallocation; not native SwiftUI layout parity'
   assert execution['module_sha256']==receipt['module_sha256']
   bound=root/'Composition.swift';bound.write_bytes(source);session=ComponentSession(bound,root/'work',selected,view_library=True)
   def wait(state,content):
    digest=hashlib.sha256(content).hexdigest();deadline=time.monotonic()+45
    while time.monotonic()<deadline:
     s=session.snapshot()
     if state=='ready' and s['state']=='ready' and s['frame']['source_sha256']==digest:return s
     if state=='error' and s['state']=='error' and s['attempts'] and s['attempts'][-1].get('source_sha256')==digest:return s
     time.sleep(.03)
    raise TimeoutError('Source watch '+state+' deadline')
   try:
    session.start();first=wait('ready',source);good=first['frame'];report['controls'].append(dict(name='initial',source_sha256=good['source_sha256'],pixel_sha256=good['pixel_sha256']))
    edit=source.replace(b'}.padding(4)',b'}.padding(5)');assert edit!=source;bound.write_bytes(edit);changed=wait('ready',edit);good=changed['frame'];assert good['pixel_sha256']!=first['frame']['pixel_sha256']
    report['controls'].append(dict(name='actual Swift layout source edit',source_sha256=good['source_sha256'],pixel_sha256=good['pixel_sha256']))
    failures=[('unsupported API compile rejection',source.replace(b'Color.blue',b'Color.blue.font(1)'),['font'],'Swift compiler missing member'),('invalid padding runtime admission trap',source.replace(b'}.padding(4)',b'}.padding(17)'),['unreachable','RuntimeError'],'WASM unreachable trap before acceptance')]
    if a.fixture=='semantic':
     failures[0]=('unsupported API compile rejection',source.replace(b'Color.primary',b'Color.primary.font(1)',1),['font'],'Swift compiler missing member')
     failures.append(('unsupported semantic style compiler rejection',source.replace(b'Color.primary',b'Color.tertiary',1),['tertiary'],'Swift compiler unsupported semantic style'))
    if a.fixture=='optional':failures.append(('non-View optional branch compile rejection',source.replace(b'Color.green.frame(width: 12, height: 8)',b'1'),['View','buildExpression'],'Swift compiler View constraint rejection'))
    if a.fixture=='rounded':
     for label,value in [('negative',b'-1'),('above subset',b'21')]:
      failures.append(('invalid corner radius '+label+' runtime admission trap',source.replace(b'cornerRadius: 12',b'cornerRadius: '+value),['unreachable','RuntimeError'],'WASM unreachable trap before acceptance'))
     failures.append(('unsupported fill type compiler rejection',source.replace(b'.fill(.red)',b'.fill(1)'),['Color'],'Swift compiler fill type rejection'))
    if a.fixture=='measurement':
     failures.append(('measured padding overflow runtime trap',source.replace(b'.padding(2)',b'.padding(16)'),['unreachable','RuntimeError'],'WASM measured Size bound trap'))
     failures.append(('negative Size proposal runtime trap',source.replace(b'        ZStack {',b'        let _ = Size(width: -1,height: 4)\n        ZStack {',1),['unreachable','RuntimeError'],'WASM Size bound trap'))
     failures.append(('unsupported background type compiler rejection',source.replace(b'.background(.red)',b'.background(1)'),['Color'],'Swift compiler background type rejection'))
    if a.fixture=='hstack':
     for label,value in [('negative',b'-1'),('above subset',b'17')]:
      failures.append(('invalid HStack spacing '+label+' runtime trap',source.replace(b'HStack(spacing: 4)',b'HStack(spacing: '+value+b')'),['unreachable','RuntimeError'],'WASM HStack spacing bound trap'))
     failures.append(('HStack children exceed proposal runtime trap',source.replace(b'Color.red.frame(width: 12, height: 8)',b'Color.red.frame(width: 40, height: 8)'),['unreachable','RuntimeError'],'WASM HStack proposal bound trap'))
     failures.append(('HStack unstable mixed flexibility runtime trap',source.replace(b'Color.red.frame(width: 12, height: 8)',b'Color.red'),['unreachable','RuntimeError'],'WASM HStack unstable fitting rejection'))
     failures.append(('unsupported HStack arity compiler rejection',source.replace(b'                TrailingView(visible: showAccent)',b'                TrailingView(visible: showAccent)\n                Color.clear'),['extra argument','buildBlock'],'Swift compiler HStack builder arity rejection'))
    if a.fixture=='vstack':
     for label,value in [('negative',b'-1'),('above subset',b'17')]:
      failures.append(('invalid VStack spacing '+label+' runtime trap',source.replace(b'VStack(spacing: 4)',b'VStack(spacing: '+value+b')'),['unreachable','RuntimeError'],'WASM VStack spacing bound trap'))
     failures.append(('VStack children exceed major proposal runtime trap',source.replace(b'Color.green.frame(width: 20, height: 6)',b'Color.green.frame(width: 20, height: 30)'),['unreachable','RuntimeError'],'WASM VStack major proposal bound trap'))
     failures.append(('VStack unstable mixed flexibility runtime trap',source.replace(b'Color.green.frame(width: 20, height: 6)',b'Color.green'),['unreachable','RuntimeError'],'WASM VStack unstable fitting rejection'))
     failures.append(('unsupported VStack arity compiler rejection',source.replace(b'                FooterView(visible: showAccent)',b'                FooterView(visible: showAccent)\n                Color.clear'),['extra argument','buildBlock'],'Swift compiler VStack builder arity rejection'))
    if a.fixture=='environment':
     failures.append(('unsupported environment key compiler rejection',source.replace(b'.colorScheme',b'.locale'),['locale'],'Swift compiler unsupported environment key'))
     failures.append(('unsupported colorScheme value compiler rejection',source.replace(b'.environment(.colorScheme, .dark)',b'.environment(.colorScheme, 1)'),['ColorScheme'],'Swift compiler environment value type rejection'))
    if a.fixture=='opacity':
     for label,value in [('above one',b'1.1'),('negative',b'-0.1'),('NaN',b'Double.nan'),('infinity',b'Double.infinity')]:
      failures.append(('invalid opacity '+label+' runtime admission trap',source.replace(b'.opacity(0.5)',b'.opacity('+value+b')'),['unreachable','RuntimeError'],'WASM unreachable trap before acceptance'))
    for label,bad,expected_diagnostics,category in failures:
     assert bad!=source;bound.write_bytes(bad);failed=wait('error',bad);assert failed['frame']==good
     diagnostic=failed['attempts'][-1]['error']
     assert any(part in diagnostic for part in expected_diagnostics)
     excerpt=redact(diagnostic,root,selected)
     report['controls'].append(dict(name=label,retained_module_sha256=good['sha256'],retained_pixel_sha256=good['pixel_sha256'],failed_source_sha256=hashlib.sha256(bad).hexdigest(),diagnostic_category=category,bounded_diagnostic_sha256=hashlib.sha256(diagnostic.encode()).hexdigest(),bounded_diagnostic_redacted=excerpt))
    bound.write_bytes(source);restored=wait('ready',source);assert restored['frame']['pixel_sha256']==first['frame']['pixel_sha256'];assert restored['frame']['instance_generation']==3
    report['controls'].append(dict(name='restore',pixel_sha256=restored['frame']['pixel_sha256'],instance_generation=3))
   finally:session.close()
   assert not session.thread.is_alive();report['watcher_joined']=True
  report.update(state='passed',build=receipt,execution=execution)
 except Exception as error:report.update(state='failed',error=str(error)[-2000:]);raise
 finally:
  a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(report,indent=2)+'\n')
 print(json.dumps(dict(state=report['state'],frames=len(execution['frames']),controls=len(report['controls']))))
if __name__=='__main__':main()
