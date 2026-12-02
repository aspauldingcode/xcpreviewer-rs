"""Parser-only portable source admission; no compiler, renderer or Apple tools."""
import hashlib,sys
from pathlib import Path
from project import resolve_source
from source_binding import describe_source_binding
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'tools/re'))
from reloop.primarygrammar import parse


def check_source(path,target=None):
    value=dict(schema_version=1,ok=False,stage='binding',backend='portable-subset',language='primary-layers-v2',
        compiler_executed=False,wasm_executed=False,general_swiftui_qualified=False,
        capabilities=dict(source_bytes_max=4096,source_encoding='ascii',layers=3,geometry_min=1,geometry_max=64,
            alpha_denominator=8,uniform_padding_max=31,layer_orders=['blue/red/green','green/red/blue'],
            unsupported=['Swift declarations/imports','Text','Button/state/input','general layout','resources/packages','Apple targets']))
    try:
        source,extra,project=resolve_source(path,None,target)
        value['source_binding']=describe_source_binding(source,project)
        if extra:raise ValueError('Portable admission selects only one source; multi-source project requires an explicit compatible compiler')
        value['stage']='read'
        if not source.is_file() or source.resolve()!=source:raise ValueError('Selected source must retain its regular-file identity')
        with source.open('rb') as stream:raw=stream.read(4097)
        if len(raw)>4096:raise ValueError('Portable source exceeds 4096 bytes')
        text=raw.decode('ascii');value.update(source_sha256=hashlib.sha256(raw).hexdigest(),source_bytes=len(raw),stage='parse')
        config=parse(text);value.update(ok=True,stage='complete',config=config)
    except (OSError,ValueError,UnicodeError) as error:value.update(error_type=type(error).__name__,error=str(error)[-1800:])
    return value
