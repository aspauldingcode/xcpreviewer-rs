"""Bounded original LLVM/Node wasm32 toolchain probe; no Apple SDK dependency."""
import hashlib,importlib.util,json,os,platform,resource,signal,subprocess,tempfile,time
from pathlib import Path


class ToolFailure(RuntimeError):
    def __init__(self,message,cleanup=None):super().__init__(message);self.cleanup=cleanup or {}


def run_tool(args,*,timeout=3,limit=65536,env=None,cancelled=None):
    def child_limits():
        _,hard=resource.getrlimit(resource.RLIMIT_FSIZE)
        resource.setrlimit(resource.RLIMIT_FSIZE,(limit if hard==resource.RLIM_INFINITY else min(limit,hard),hard))
    with tempfile.TemporaryFile() as out,tempfile.TemporaryFile() as err:
        if cancelled is not None and cancelled.is_set():raise ToolFailure('Owned tool cancelled before launch',dict(root_reaped=True,not_launched=True))
        process=subprocess.Popen(args,stdout=out,stderr=err,start_new_session=True,preexec_fn=child_limits,env=env)
        try:
            if cancelled is None:process.wait(timeout=timeout)
            else:
                deadline=time.monotonic()+timeout
                while process.poll() is None:
                    remaining=deadline-time.monotonic()
                    if remaining<=0:raise subprocess.TimeoutExpired(args,timeout)
                    if cancelled.wait(min(.05,remaining)):raise ToolFailure('Owned tool cancelled')
        except BaseException as error:
            try:
                if process.poll() is None:os.killpg(process.pid,signal.SIGKILL)
            except ProcessLookupError:pass
            try:process.wait(timeout=2)
            except subprocess.TimeoutExpired:
                raise ToolFailure('Owned tool cleanup exceeded 2 seconds',dict(root_reaped=False,returncode=process.poll())) from None
            if isinstance(error,ToolFailure):raise ToolFailure(str(error),dict(root_reaped=True,returncode=process.returncode)) from None
            if not isinstance(error,subprocess.TimeoutExpired):raise
            raise ToolFailure('Tool command exceeded '+str(timeout)+' seconds',dict(root_reaped=True,returncode=process.returncode)) from None
        out.seek(0);err.seek(0);stdout=out.read(limit+1);stderr=err.read(limit+1)
        cleanup=dict(root_reaped=True,returncode=process.returncode)
        if len(stdout)>=limit or len(stderr)>=limit or process.returncode==-signal.SIGXFSZ:raise ToolFailure('Tool output budget exceeded',cleanup)
        if process.returncode:raise ToolFailure('Tool failed: '+stderr.decode(errors='replace')[-2000:],cleanup)
        return stdout


def check_portable_toolchain(clang,wasm_ld,node,*,runner=None,pillow_available=None):
    run=runner or run_tool
    host=platform.system();host='macos' if host=='Darwin' else host.lower()
    result=dict(schema_version=1,ok=False,stage='paths',host_platform=host,scope='bounded-original-wasm-toolchain-probe',apple_target=None,uses_xcode_sdk=False,tools={})
    private=None
    try:
        for name,value in [('clang',clang),('wasm_ld',wasm_ld),('node',node)]:
            if not value or not Path(value).is_file() or not os.access(value,os.X_OK):raise ValueError('Missing executable tool: '+name)
            path=Path(value).absolute();result['tools'][name]=dict(invocation=str(path),resolved_path=str(path.resolve()))
        result['stage']='dependencies'
        available=importlib.util.find_spec('PIL') is not None if pillow_available is None else pillow_available
        result['python_pillow_available']=available
        if not available:raise ValueError('Python Pillow is required by the existing source renderer')
        result['stage']='versions'
        for name,tool in result['tools'].items():
            result['active_tool']=name
            text=run([tool['invocation'],'--version'],timeout=10).decode(errors='replace').strip()
            if not text:raise ValueError('Tool returned no version identity')
            tool['version']=text.splitlines()[0][:500]
        result.pop('active_tool',None)
        result['stage']='compile'
        with tempfile.TemporaryDirectory(prefix='canvas-portable-preflight-') as name:
            private=Path(name);source=private/'probe.c';module=private/'probe.wasm'
            source.write_text('unsigned canvas_toolchain_probe(unsigned x) { return x * 3u + 1u; }\n')
            run([result['tools']['clang']['invocation'],'--target=wasm32','-O2','-nostdlib','-fno-builtin','-fuse-ld='+result['tools']['wasm_ld']['invocation'],str(source),'-Wl,--no-entry','-Wl,--export=canvas_toolchain_probe','-Wl,--export-memory','-Wl,--initial-memory=131072','-Wl,--max-memory=131072','-o',str(module)],timeout=10)
            raw=module.read_bytes()
            if raw[:8]!=b'\0asm\x01\0\0\0':raise ValueError('Expected wasm32 module')
            result['stage']='execute'
            script="const fs=require('fs');(async()=>{const m=await WebAssembly.compile(fs.readFileSync(process.argv[1]));const e=(await WebAssembly.instantiate(m,{})).exports;console.log(JSON.stringify({probe:e.canvas_toolchain_probe(7),memory_bytes:e.memory.buffer.byteLength,imports:WebAssembly.Module.imports(m).length}));})();"
            receipt=json.loads(run([result['tools']['node']['invocation'],'-e',script,str(module)],timeout=5))
            if receipt!=dict(probe=22,memory_bytes=131072,imports=0):raise ValueError('Probe ABI mismatch')
            result.update(ok=True,stage='complete',execution=receipt,module_sha256=hashlib.sha256(raw).hexdigest(),swiftui_qualified=False,browser_qualified=False)
    except (OSError,ValueError,RuntimeError,AssertionError,subprocess.SubprocessError) as error:
        message=str(error)
        if private:message=message.replace(str(private),'<owned-probe>')
        result.update(error_type=type(error).__name__,error=message[-2500:])
        if isinstance(error,ToolFailure):result['cleanup']=error.cleanup
    return result
