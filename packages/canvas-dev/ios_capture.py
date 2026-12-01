"""Physical iOS27+ snapshot producer; no Simulator or Mac substitution."""
from pathlib import Path
import datetime, hashlib, json, plistlib, shutil, time, secrets, io

BUNDLE = 'com.aspauldingcode.librecanvas.preview'

def startup_summary(path,build):
    value=json.loads(Path(path).read_text())
    if not isinstance(value,dict) or value.get('build')!=build:return None
    events=value.get('events')
    if not isinstance(events,list) or not events or not isinstance(events[-1],dict):return None
    event=events[-1];phase=event.get('phase')
    if phase not in ['appInit','viewAppeared','serveEntered','serveAfterDelay','serveCancelled','initialAttempt','initialError']:return None
    result={'phase':phase}
    for key,limit in [('applicationState',2),('foregroundScenes',64),('keyWindows',64)]:
        item=event.get(key)
        if type(item) is int and 0<=item<=limit:result[key]=item
    return result

def capture(command, source, extras, factory, work, device, scheme, scale, *, swift_version="6", default_isolation=None):
    work=Path(work); app=work/'LibreCanvas.app';app.mkdir()
    bundle=BUNDLE+'.'+hashlib.sha256(str(work.parent).encode()).hexdigest()[:10]
    def run(args, timeout=20):return command(args,json_output=False,timeout=timeout)
    def cli(args):return run(['xcrun','devicectl',*args,'--timeout','15'])
    info=work/'device.json'
    cli(['device','info','details','--device',device,'--json-output',str(info)])
    result=json.loads(info.read_text())['result'];hardware=result['hardwareProperties'];properties=result['deviceProperties']
    if hardware.get('reality')!='physical' or hardware.get('platform')!='iOS':raise ValueError('Select a physical iOS device; Simulator is not supported')
    if int(properties['osVersionNumber'].split('.')[0])<27:raise ValueError('Physical preview requires iOS27+')
    if properties.get('developerModeStatus')!='enabled':raise ValueError('Enable developer mode yourself before using the physical iOS backend; no device setting was changed')
    udid=hardware['udid']; identities=run(['security','find-identity','-v','-p','codesigning']).decode()
    chosen=None
    for path in (Path.home()/'Library/Developer/Xcode/UserData/Provisioning Profiles').glob('*.mobileprovision'):
        profile=plistlib.loads(run(['security','cms','-D','-i',str(path)]))
        ent=profile.get('Entitlements',{});identifier=ent.get('application-identifier','')
        if not ent.get('get-task-allow') or udid not in profile.get('ProvisionedDevices',[]):continue
        if profile['ExpirationDate']<datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None):continue
        team=profile['TeamIdentifier'][0]
        if identifier not in [team+'.*',team+'.'+bundle]:continue
        for certificate in profile['DeveloperCertificates']:
            identity=hashlib.sha1(certificate).hexdigest().upper()
            if identity in identities:chosen=(path,profile,identity,team);break
        if chosen:break
    if not chosen:raise RuntimeError('No existing development profile/certificate authorizes this device and Libre Canvas bundle; no profile/account was changed')
    path,profile,identity,team=chosen
    sdk=run(['xcrun','--sdk','iphoneos','--show-sdk-path']).decode().strip()
    version=run(['xcrun','--sdk','iphoneos','--show-sdk-version']).decode().strip()
    if int(version.split('.')[0])<27:raise ValueError('Physical preview requires iOS SDK27+')
    build=secrets.token_hex(12)
    output_name='frame-'+secrets.token_hex(12)+'.png'
    template=Path(__file__).with_name('IOSRecaptureHost.swift.template').read_text()
    wrapper=work/'IOSHost.swift';wrapper.write_text(template.replace('__PREVIEW_CONTENT__',factory+'()').replace('__SCHEME__','.'+scheme).replace('__SCALE__',str(scale)).replace('__OUTPUT__',output_name).replace('__BUILD__',build))
    args=['xcrun','swiftc','-parse-as-library','-swift-version',swift_version,'-sdk',sdk,'-target','arm64-apple-ios27.0']
    if default_isolation in ['MainActor','nonisolated']:args+=['-default-isolation',default_isolation]
    run(args+[str(source),*[str(p) for p in extras],str(wrapper),'-o',str(app/'LibreCanvas'),'-Xlinker','-rpath','-Xlinker','@executable_path/Frameworks'],timeout=60)
    (app/'Info.plist').write_bytes(plistlib.dumps(dict(CFBundleIdentifier=bundle,CFBundleExecutable='LibreCanvas',CFBundleName='Libre Canvas',CFBundlePackageType='APPL',CFBundleVersion='1',CFBundleShortVersionString='1.0',MinimumOSVersion='27.0',LSRequiresIPhoneOS=True,UIDeviceFamily=[1,2],UILaunchScreen={},UIApplicationSceneManifest={'UIApplicationSupportsMultipleScenes':True})))
    shutil.copyfile(path,app/'embedded.mobileprovision')
    ent={'application-identifier':team+'.'+bundle,'com.apple.developer.team-identifier':team,'get-task-allow':True}
    entitlement=work/'entitlements.plist';entitlement.write_bytes(plistlib.dumps(ent))
    run(['codesign','--force','--sign',identity,'--entitlements',str(entitlement),'--generate-entitlement-der',str(app)])
    cli(['device','install','app','--device',device,str(app)])
    cli(['device','process','launch','--device',device,'--terminate-existing',bundle])
    metadata=work/'receipt.json';last=None
    for _ in range(8):
        try:
            cli(['device','copy','from','--device',device,'--domain-type','appDataContainer','--domain-identifier',bundle,'--source','Documents/LibreCanvasCapture/'+output_name+'.json','--destination',str(metadata)])
            break
        except RuntimeError as error:last=error;time.sleep(.5)
    if not metadata.exists():
        summary=None
        try:
            startup=work/'startup.json'
            cli(['device','copy','from','--device',device,'--domain-type','appDataContainer','--domain-identifier',bundle,'--source','Documents/LibreCanvasCapture/startup.json','--destination',str(startup)])
            summary=startup_summary(startup,build)
        except (RuntimeError,OSError,ValueError):pass
        raise RuntimeError('Physical app produced no snapshot receipt; startup='+json.dumps(summary)+': '+str(last))
    meta=json.loads(metadata.read_text())
    if meta.get('build')!=build or meta.get('request')!=output_name:raise ValueError('Physical capture receipt mismatch')
    if meta.get('captureError'):raise RuntimeError('Initial native iOS capture failed: '+str(meta['captureError']))
    if meta.get('applicationState')!=0 or not meta.get('drawSucceeded'):raise ValueError('Initial iOS capture was not active and complete')
    png=work/'frame.png'
    cli(['device','copy','from','--device',device,'--domain-type','appDataContainer','--domain-identifier',bundle,'--source','Documents/LibreCanvasCapture/'+output_name,'--destination',str(png)])
    data,width,height=decode_png(png,scale)
    receipt=dict(width=width//scale,height=height//scale,producer='physical iOS UIWindow.drawHierarchy',deployment_target='arm64-apple-ios27.0',sdk_version=version,device_os=properties['osVersionNumber'],device_model=hardware['marketingName'],native_backing_width=width,native_backing_height=height)
    context=dict(device=device,bundle=bundle,build=build,process=meta['process'],receipt=receipt,scale=scale)
    return data,receipt,context

def decode_png(png,scale):
    from PIL import Image, ImageCms
    with Image.open(png) as image:
        rgba=image.convert('RGBA')
        if image.info.get('icc_profile'):
            try:
                profile=ImageCms.ImageCmsProfile(io.BytesIO(image.info['icc_profile']))
                space=profile.profile.xcolor_space.strip().upper()
                if space not in ['GRAY','RGB']:raise ValueError('Unsupported color space '+space)
                source=image.convert('L' if space=='GRAY' else 'RGB')
                rgb=ImageCms.profileToProfile(source,profile,ImageCms.createProfile('sRGB'),outputMode='RGB')
                alpha=rgba.getchannel('A');rgba=rgb.convert('RGBA');rgba.putalpha(alpha)
            except (ImageCms.PyCMSError,ValueError,OSError) as error:
                raise ValueError('Unsupported native iOS color profile: '+str(error)) from error
        width,height=rgba.size;pixels=bytearray(rgba.tobytes())
    for i in range(0,len(pixels),4):
        r,g,b,a=pixels[i:i+4];pixels[i:i+4]=bytes((b*a//255,g*a//255,r*a//255,a))
    data=plistlib.dumps({'bitmapDescription':{'data':bytes(pixels),'width':width,'height':height,'bytesPerRow':width*4,'bitmapInfo':8194,'bitsPerPixel':32,'bitsPerComponent':8,'byteOrder':'little','colorSpace':'kCGColorSpaceSRGB'},'scaleFactor':scale,'selectableRegions':[],'snapshotCornerRadius':0},fmt=plistlib.FMT_BINARY)
    return data,width,height

def recapture(command,context,work):
    work=Path(work);nonce=secrets.token_hex(12);name='frame-'+nonce+'.png'
    def cli(args,timeout=5):return command(['xcrun','devicectl',*args,'--timeout',str(timeout)],json_output=False,timeout=timeout+3)
    request=work/'capture-request.json';request.write_text(json.dumps({'build':context['build'],'id':nonce}))
    cli(['device','process','launch','--device',context['device'],'--activate',context['bundle']])
    cli(['device','copy','to','--device',context['device'],'--domain-type','appDataContainer','--domain-identifier',context['bundle'],'--source',str(request),'--destination','Documents/LibreCanvasCapture'])
    metadata=work/'receipt.json'
    deadline=time.monotonic()+10
    while True:
        try:
            cli(['device','copy','from','--device',context['device'],'--domain-type','appDataContainer','--domain-identifier',context['bundle'],'--source','Documents/LibreCanvasCapture/'+name+'.json','--destination',str(metadata)],timeout=5)
            break
        except RuntimeError as error:
            message=str(error).lower()
            node='failed to retrieve the file node for documents/librecanvascapture/'+name.lower()+'.json'
            missing=any(text in message for text in ['no such file','not found','does not exist',"doesn't exist",'doesn’t exist']) or (node in message and 'error 7000' in message)
            if not missing or time.monotonic()>=deadline:raise
            time.sleep(.25)
    meta=json.loads(metadata.read_text())
    if meta.get('build')!=context['build'] or meta.get('process')!=context['process'] or meta.get('request')!=name:
        raise RuntimeError('iOS app identity changed; rebuild before recapturing. State preservation is not assumed.')
    if meta.get('captureError'):raise RuntimeError('Native iOS capture failed: '+str(meta['captureError']))
    if meta.get('applicationState')!=0 or not meta.get('drawSucceeded'):
        raise RuntimeError('iOS app was not active during capture; last frame retained')
    png=work/'frame.png'
    cli(['device','copy','from','--device',context['device'],'--domain-type','appDataContainer','--domain-identifier',context['bundle'],'--source','Documents/LibreCanvasCapture/'+name,'--destination',str(png)])
    data,width,height=decode_png(png,context['scale'])
    old=context['receipt']
    if (width,height)!=(old['native_backing_width'],old['native_backing_height']):raise ValueError('iOS capture dimensions changed; rebuild the preview')
    return data
