import sys,re,json,fcntl,struct
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'tools/re'))
from reloop.cachebind import Cache
class CurrentCache(Cache):
 def __init__(self,root):
  self.root=Path(root);self.maps=[];self.reads={}
  files=sorted(self.root.glob('dyld_shared_cache_arm64e*'))
  if len(files)>128:raise ValueError('Current cache file count limit128')
  self.file_count=len(files)
  for p in files:
   if p.suffix=='.map':continue
   with p.open('rb') as f:
    h=f.read(0x160)
    if not h.startswith(b'dyld_'):continue
    off,count=struct.unpack_from('<II',h,16)
    if count>64:raise ValueError('Mapping count limit64')
    f.seek(off);d=f.read(count*32)
    if len(d)!=count*32:raise ValueError('Truncated mappings')
    for i in range(count):
     a,size,fo,_,_=struct.unpack_from('<QQQII',d,i*32)
     if not 0<size<1<<40 or a+size>=1<<64:raise ValueError('Mapping extent')
     self.maps.append((a,a+size,fo,p))

def qualify_source():
 root=Path('/System/Volumes/Preboot/Cryptexes/OS/System/Library/dyld')
 target='/System/Library/PrivateFrameworks/PreviewsServices.framework/Versions/A/PreviewsServices'
 matched=False;base=None
 for line in (root/'dyld_shared_cache_arm64e.map').read_text().splitlines():
  if line.startswith('/'):matched=line==target
  elif matched and '__TEXT ' in line:
   base=int(re.findall('0x[0-9A-Fa-f]+',line)[0],16);break
 if base is None:raise ValueError('Unique Services map entry required')
 c=CurrentCache(root);_,uuid=c.exports(base)
 assert uuid=='72aa1cfd473a3cb8beaa1e3b28096636'
 import hashlib
 ranges=[]
 for name,start,size in [('class-metadata',0x9a2c,36),('raw-initializer',0xaca4,260),('ordinary-allocation-window',0xae8c,44),('outer-forwarders',0x359c,272),('activate-wrapper',0x50b8,52),('send-oneway',0x50ec,640),('invalidate',0x4df4,708)]:
  data=c.read(base+start,size);ranges.append(dict(name=name,offset=hex(start),bytes=size,sha256=hashlib.sha256(data).hexdigest()))
 def branch(offset):
  w=struct.unpack('<I',c.read(base+offset,4))[0]
  assert w>>26 in [5,37]
  n=w&0x3ffffff
  return base+offset+4*(n-(1<<26) if n&(1<<25) else n)
 for call,expected in [(0xae8c,0x9a2c),(0xaea8,0xaca4),(0x35b0,0x4df4),(0x364c,0x50b8),(0x3678,0x50ec)]:assert branch(call)==base+expected
 assert struct.unpack('<II',c.read(base+0xae90,8))==(0x52800e01,0x528000e2)
 from reloop.cachebind import export_names
 bindings=[]
 for call,expected in [(0xacf0,'_swift_allocObject'),(0xad00,'_swift_weakInit'),(0xad60,'__Block_copy'),(0xad70,'_swift_unknownObjectRetain'),(0xad78,'_swift_release'),(0xad84,'_xpc_connection_set_event_handler'),(0xad8c,'__Block_release'),(0x9a40,'_objc_opt_self'),(0x5320,'_xpc_connection_send_message')]:
  info=c.stub(branch(call));path,b,_=c.image(info['target']);trie,u=c.exports(b)
  names=[r['name'] for r in export_names(trie,info['target']-b)]
  assert expected in names
  bindings.append(dict(call=hex(call),export=expected,image=path,uuid=u))
 from reloop.discriminants import pc_relative
 slots=[]
 for offset,expected,slot in [(0x50d4,'xpc_connection_activate',0x2d80a7668),(0x505c,'xpc_connection_cancel',0x2d80a7670)]:
  a,b=struct.unpack('<II',c.read(base+offset,8))
  assert a&0x9f00001f==0x90000010 and b&0xffc003ff==0xf9400210
  assert pc_relative(a,base+offset,True)+((b>>10)&4095)*8==slot
  slots.append(dict(instruction=hex(offset),slot_relative_to_image=hex(slot-base),expected_export=expected,
                    qualification='Compare actual dyld-resolved slot against dlsym in owned helper before metadata/calls'))
 return dict(services_uuid=uuid,services_unslid_base=hex(base),cache_file_count=c.file_count,
             current_reader_bounds=dict(files=128,mappings_per_file=64,read_bytes=4194304),
             legacy_reader_failure='64-file guard rejected84 current cache files before any native invocation; generic reader unchanged',
             ranges=ranges,bindings=bindings,runtime_slots=slots,source_only=True,ordinary_service_factory_invoked=False,
             scope='Current raw constructor and one-way lower XPC transport only; no hostToSim or outer service construction')
