#!/usr/bin/env python3
"""Local public UIKit/Catalyst qualification; no phone, Simulator or input injection."""
from pathlib import Path
import argparse,hashlib,json,plistlib,re,secrets,subprocess,sys,tempfile

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'packages/canvas-dev'))
import server

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source',type=Path,default=ROOT/'examples/canvas-demos/UIKitCompatibility.swift')
    parser.add_argument('--factory',default='makePreview')
    parser.add_argument('--width',type=int,default=390);parser.add_argument('--height',type=int,default=640)
    parser.add_argument('--scale',type=int,choices=[1,2],default=2)
    parser.add_argument('--scheme',choices=['light','dark'],default='light')
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    if not (64<=args.width<=1600 and 64<=args.height<=1600):parser.error('Viewport must be64–1600 points')
    if not re.fullmatch(r'[A-Za-z_][A-Za-z_0-9]*',args.factory):parser.error('Factory must be one Swift identifier')
    cache=Path.home()/'.cache/libre-canvas/catalyst-probes';cache.mkdir(parents=True,exist_ok=True)
    work=Path(tempfile.mkdtemp(prefix='probe-',dir=cache));nonce=secrets.token_hex(12)
    result=dict(classification='native public UIKit on local Mac Catalyst; compatibility rendering',
        target='arm64-apple-ios27.0-macabi',scheme=args.scheme,requested_points=[args.width,args.height],
        scale=args.scale,real_phone_used=False,simulator_used=False,input_verified=False,browser_verified=False,passed=False)
    stage='prepare'
    try:
        source,_=server.preview_snapshot(args.source.read_text());source,_=server.strip_preview_blocks(source)
        (work/'Source.swift').write_text(source)
        app=work/'Probe.app';mac=app/'Contents/MacOS';mac.mkdir(parents=True)
        png=work/'capture.png';receipt=work/'receipt.json'
        host=(ROOT/'tools/re/fixtures/CatalystCompatibilityHost.swift.template').read_text()
        values={'__FACTORY__':args.factory,'__WIDTH__':str(args.width),'__HEIGHT__':str(args.height),'__SCALE__':str(args.scale),'__SCHEME__':'.'+args.scheme,'__SCHEME_NAME__':args.scheme,'__NONCE__':nonce,'__BPLIST__':json.dumps(str(work/'capture.bplist'),ensure_ascii=False),'__OUTPUT__':json.dumps(str(png),ensure_ascii=False),'__RECEIPT__':json.dumps(str(receipt),ensure_ascii=False)}
        for key,value in values.items():host=host.replace(key,value)
        (work/'Host.swift').write_text(host)
        (app/'Contents/Info.plist').write_bytes(plistlib.dumps(dict(CFBundleIdentifier='com.aspauldingcode.librecanvas.catalystprobe',CFBundleName='Libre Canvas UIKit Compatibility',CFBundleExecutable='Probe',CFBundlePackageType='APPL',CFBundleVersion='1',CFBundleShortVersionString='1.0',CFBundleSupportedPlatforms=['MacOSX'],LSMinimumSystemVersion='27.0',MinimumOSVersion='27.0',UIDeviceFamily=[2],UIApplicationSceneManifest={'UIApplicationSupportsMultipleScenes':True},NSHighResolutionCapable=True,LSUIElement=True)))
        with server.native_controller():
            stage='sdk'
            sdk=Path(subprocess.check_output(['xcrun','--sdk','macosx','--show-sdk-path'],text=True,timeout=10).strip())
            version=subprocess.check_output(['xcrun','--sdk','macosx','--show-sdk-version'],text=True,timeout=10).strip()
            settings=json.loads((sdk/'SDKSettings.json').read_text())
            if int(version.split('.')[0])<27 or 'iosmac' not in settings['SupportedTargets']:raise ValueError('SDK27+ Catalyst target required')
            result['sdk']=version;stage='compile'
            command=['xcrun','swiftc','-parse-as-library','-swift-version','6','-sdk',str(sdk),'-target',result['target'],'-F',str(sdk/'System/iOSSupport/System/Library/Frameworks'),'-I',str(sdk/'System/iOSSupport/usr/include'),'-module-cache-path',str(cache/'module-cache'),str(work/'Source.swift'),str(work/'Host.swift'),'-o',str(mac/'Probe')]
            built=subprocess.run(command,capture_output=True,timeout=45);(work/'build.log').write_bytes(built.stdout+built.stderr)
            if built.returncode:raise RuntimeError('Owned Catalyst compilation failed')
            stage='macho'
            load=subprocess.check_output(['xcrun','vtool','-show-build',str(mac/'Probe')],text=True,timeout=10);(work/'macho.log').write_text(load)
            if not re.search(r'platform\s+MACCATALYST',load) or not re.search(r'minos\s+27\.0',load):raise ValueError('Unexpected Mach-O platform/deployment floor')
            result['macho_platform_and_floor_verified']=True;stage='runtime'
            run=subprocess.run([str(mac/'Probe')],capture_output=True,timeout=18,start_new_session=True);(work/'runtime.log').write_bytes(run.stdout+run.stderr)
            result['owned_process_exit']=run.returncode
            if run.returncode:raise RuntimeError('Owned Catalyst runtime failed')
            value=json.loads(receipt.read_text())
            if value.get('nonce')!=nonce or value.get('phase')!='captured' or not value.get('drawSucceeded'):raise ValueError('Native capture receipt mismatch')
            if [value['pointWidth'],value['pointHeight']]!=[args.width,args.height] or value['scale']!=args.scale:raise ValueError('Native viewport/scale mismatch')
            from PIL import Image
            with Image.open(png) as image:
                if image.size!=(args.width*args.scale,args.height*args.scale):raise ValueError('PNG backing extent mismatch')
                extrema=image.convert('RGB').getextrema()
                if max(high for low,high in extrema)-min(low for low,high in extrema)<32:raise ValueError('Blank capture')
                result.update(png_extent=list(image.size),background_rgb=list(image.convert('RGB').getpixel((10,10))))
            result.update(passed=True,draw_succeeded=True,application_state=value['applicationState'],idiom=value['idiom'],native_screen_scale=value['nativeScreenScale'],window_points=[value['windowWidth'],value['windowHeight']],safe_area=[value['safeAreaTop'],value['safeAreaBottom']],png_sha256=hashlib.sha256(png.read_bytes()).hexdigest())
    except Exception as error:
        if isinstance(error,subprocess.TimeoutExpired):
            (work/(stage+'-timeout.log')).write_bytes((error.stdout or b'')+(error.stderr or b''))
        (work/'failure.log').write_text(type(error).__name__+': '+str(error))
        result.update(failed_stage=stage,failure_type=type(error).__name__)
    args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result))
    if not result['passed']:raise SystemExit(1)

if __name__=='__main__':main()
