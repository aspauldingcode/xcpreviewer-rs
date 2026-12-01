"""Public local UIKit/Catalyst compatibility snapshots; never contacts a device."""
from pathlib import Path
import hashlib,json,platform,plistlib,re,secrets

ROOT=Path(__file__).resolve().parents[2]

def prepare(command,source,extras,factory,work,width,height,scheme,scale,*,swift_version='6',default_isolation=None,live=False):
    if not re.fullmatch(r'[A-Za-z_][A-Za-z_0-9]*',factory):raise ValueError('Choose a zero-argument Swift factory or View')
    if scheme not in ['light','dark'] or scale not in [1,2]:raise ValueError('Choose Light/Dark and1x/2x')
    work=Path(work);nonce=secrets.token_hex(12)
    def run(args,timeout=10):return command(args,json_output=False,timeout=timeout)
    sdk=Path(run(['xcrun','--sdk','macosx','--show-sdk-path']).decode().strip())
    version=run(['xcrun','--sdk','macosx','--show-sdk-version']).decode().strip()
    settings=json.loads((sdk/'SDKSettings.json').read_text())
    if int(version.split('.')[0])<27 or 'iosmac' not in settings.get('SupportedTargets',{}):raise ValueError('Catalyst requires SDK27+ with local UIKit support')
    target=platform.machine()+'-apple-ios27.0-macabi'
    app=work/'UIKitCompatibility.app';mac=app/'Contents/MacOS';mac.mkdir(parents=True)
    output=work/'capture.bplist';png=work/'capture.png';receipt=work/'receipt.json'
    template=(ROOT/('packages/canvas-dev/CatalystLiveHost.swift.template' if live else 'tools/re/fixtures/CatalystCompatibilityHost.swift.template')).read_text()
    values={'__FACTORY__':factory,'__WIDTH__':str(width),'__HEIGHT__':str(height),'__SCALE__':str(scale),'__SCHEME__':'.'+scheme,'__SCHEME_NAME__':scheme,'__NONCE__':nonce,'__OUTPUT__':json.dumps(str(png),ensure_ascii=False),'__RECEIPT__':json.dumps(str(receipt),ensure_ascii=False),'__BPLIST__':json.dumps(str(output),ensure_ascii=False)}
    for key,value in values.items():template=template.replace(key,value)
    host=work/'CatalystHost.swift';host.write_text(template)
    (app/'Contents/Info.plist').write_bytes(plistlib.dumps(dict(CFBundleIdentifier='com.aspauldingcode.librecanvas.catalystsnapshot'+('.'+hashlib.sha256(str(work).encode()).hexdigest()[:12] if live else ''),CFBundleName='Libre Canvas UIKit Compatibility',CFBundleExecutable='UIKitCompatibility',CFBundlePackageType='APPL',CFBundleVersion='1',CFBundleShortVersionString='1.0',CFBundleSupportedPlatforms=['MacOSX'],LSMinimumSystemVersion='27.0',MinimumOSVersion='27.0',UIDeviceFamily=[2],UIApplicationSceneManifest={'UIApplicationSupportsMultipleScenes':True},NSHighResolutionCapable=True,LSUIElement=not live)))
    args=['xcrun','swiftc','-parse-as-library','-swift-version',swift_version,'-sdk',str(sdk),'-target',target,'-module-cache-path',str(work.parent/'module-cache'),'-F',str(sdk/'System/iOSSupport/System/Library/Frameworks'),'-I',str(sdk/'System/iOSSupport/usr/include')]
    if default_isolation in ['MainActor','nonisolated']:args+=['-default-isolation',default_isolation]
    executable=mac/'UIKitCompatibility'
    run(args+[str(source),*[str(p) for p in extras],str(host),'-o',str(executable)],timeout=45)
    load=run(['xcrun','vtool','-show-build',str(executable)]).decode()
    if not re.search(r'platform\s+MACCATALYST',load) or not re.search(r'minos\s+27\.0',load):raise ValueError('Unexpected Catalyst platform/deployment target')
    metadata=dict(producer='Mac Catalyst UIKit compatibility',compiler_version='Swift / local Catalyst',deployment_target=target,sdk_version=version,source_sha256=hashlib.sha256(Path(source).read_bytes()).hexdigest())
    return executable,metadata,nonce

def capture(command,source,extras,factory,work,width,height,scheme,scale,*,swift_version='6',default_isolation=None):
    work=Path(work)
    executable,metadata,nonce=prepare(command,source,extras,factory,work,width,height,scheme,scale,swift_version=swift_version,default_isolation=default_isolation)
    command([str(executable)],json_output=False,timeout=18)
    receipt=work/'receipt.json';output=work/'capture.bplist'
    value=json.loads(receipt.read_text())
    if value.get('nonce')!=nonce or value.get('phase')!='captured' or value.get('scheme')!=scheme or not value.get('drawSucceeded'):raise ValueError('Catalyst capture receipt mismatch')
    if [value['pointWidth'],value['pointHeight']]!=[width,height] or value['scale']!=scale:raise ValueError('Catalyst view bounds/scale mismatch')
    data=output.read_bytes();bitmap=plistlib.loads(data)['bitmapDescription']
    if bitmap['width']!=width*scale or bitmap['height']!=height*scale or len(bitmap['data'])!=width*height*scale**2*4:raise ValueError('Catalyst backing extent mismatch')
    return data,dict(**metadata,payload_sha256=hashlib.sha256(data).hexdigest(),native_backing_width=bitmap['width'],native_backing_height=bitmap['height'],runtime_idiom=value['idiom'],safe_area_top=value['safeAreaTop'],safe_area_bottom=value['safeAreaBottom'])
