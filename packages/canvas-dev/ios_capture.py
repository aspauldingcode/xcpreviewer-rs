"""Physical iOS27+ snapshot producer; no Simulator or Mac substitution."""
from pathlib import Path
import datetime, hashlib, json, plistlib, shutil, time, secrets, io

BUNDLE = 'com.aspauldingcode.librecanvas.preview'

def capture(command, source, extras, factory, work, device, scheme, scale, *, swift_version="6", default_isolation=None):
    from PIL import Image, ImageCms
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
    output_name='frame-'+secrets.token_hex(12)+'.png'
    template=Path(__file__).with_name('IOSHost.swift.template').read_text()
    wrapper=work/'IOSHost.swift';wrapper.write_text(template.replace('__PREVIEW_CONTENT__',factory+'()').replace('__SCHEME__','.'+scheme).replace('__SCALE__',str(scale)).replace('__OUTPUT__',output_name))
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
    png=work/'frame.png';last=None
    for _ in range(8):
        try:
            cli(['device','copy','from','--device',device,'--domain-type','appDataContainer','--domain-identifier',bundle,'--source','Documents/'+output_name,'--destination',str(png)])
            if png.exists():break
        except RuntimeError as error:last=error
        time.sleep(.5)
    if not png.exists():raise RuntimeError('Physical app produced no snapshot: '+str(last))
    with Image.open(png) as image:
        rgba=image.convert('RGBA')
        if image.info.get('icc_profile'):
            rgba=ImageCms.profileToProfile(rgba,ImageCms.ImageCmsProfile(io.BytesIO(image.info['icc_profile'])),ImageCms.createProfile('sRGB'),outputMode='RGBA')
        width,height=rgba.size;pixels=bytearray(rgba.tobytes())
    for i in range(0,len(pixels),4):
        r,g,b,a=pixels[i:i+4];pixels[i:i+4]=bytes((b*a//255,g*a//255,r*a//255,a))
    data=plistlib.dumps({'bitmapDescription':{'data':bytes(pixels),'width':width,'height':height,'bytesPerRow':width*4,'bitmapInfo':8194,'bitsPerPixel':32,'bitsPerComponent':8,'byteOrder':'little','colorSpace':'kCGColorSpaceSRGB'},'scaleFactor':scale,'selectableRegions':[],'snapshotCornerRadius':0},fmt=plistlib.FMT_BINARY)
    return data,dict(width=width//scale,height=height//scale,producer='physical iOS UIWindow.drawHierarchy',deployment_target='arm64-apple-ios27.0',sdk_version=version,device_os=properties['osVersionNumber'],device_model=hardware['marketingName'],native_backing_width=width,native_backing_height=height)
