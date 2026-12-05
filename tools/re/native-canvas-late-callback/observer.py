"""LLDB observer for one exact owned helper. No user attach or private calls."""
import json
import os
from pathlib import Path
import lldb
TRACE = {'events': [], 'ready': False, 'error': None}
KINDS = {}

def file_path(spec):
    return str(Path(spec.GetDirectory() or '') / (spec.GetFilename() or ''))

def ready(frame, location, internal):
    try:
        target = frame.GetThread().GetProcess().GetTarget()
        expected = Path(os.environ['OWNED_INGRESS_EXECUTABLE']).resolve()
        assert Path(file_path(target.GetExecutable())).resolve() == expected
        process = target.GetProcess()
        TRACE['pid'] = process.GetProcessID()
        paths = ['/System/Library/PrivateFrameworks/PreviewsServices.framework/Versions/A/PreviewsServices']
        modules = [m for m in target.module_iter() if file_path(m.GetFileSpec()) in paths]
        assert len(modules) == 1
        module = modules[0]
        uuid = module.GetUUIDString().replace('-', '').lower()
        assert uuid == '72aa1cfd473a3cb8beaa1e3b28096636'
        base = module.GetObjectFileHeaderAddress().GetLoadAddress(target)
        assert 0 < base < (1 << 63)
        for kind, offset in [('block-entry', 0x71f0), ('swift-entry', 0x7274), ('weak-owner-check', 0x7354)]:
            bp = target.BreakpointCreateByAddress(base + offset)
            assert bp.IsValid() and bp.GetNumLocations() == 1
            KINDS[bp.GetID()] = (kind, offset)
            bp.SetScriptCallbackFunction(__name__ + '.entry')
        TRACE.update(ready=True, services_uuid=uuid)
        return False
    except Exception as error:
        TRACE['error'] = 'ready: ' + repr(error)
        return True

def entry(frame, location, internal):
    try:
        target = frame.GetThread().GetProcess().GetTarget()
        kind, offset = KINDS[location.GetBreakpoint().GetID()]
        value = target.FindFirstGlobalVariable('owned_debug_phase')
        assert value.IsValid()
        phase = value.GetValueAsUnsigned()
        row = dict(kind=kind, phase=phase, offset=offset)
        TRACE['events'].append(row)
        if kind == 'weak-owner-check':
            row['owner_nonzero'] = frame.FindRegister('x0').GetValueAsUnsigned() != 0
        if kind == 'block-entry' and phase == 1:
            options = lldb.SBExpressionOptions()
            options.SetLanguage(lldb.eLanguageTypeC)
            options.SetIgnoreBreakpoints(True)
            options.SetUnwindOnError(True)
            options.SetTimeoutInMicroSeconds(500000)
            result = frame.EvaluateExpression('((unsigned (*)(void *))owned_debug_capture)((void *)$x0)', options)
            assert result.GetError().Success(), result.GetError().GetCString()
            assert result.GetValueAsUnsigned() == 1
            row['actual_block_copy_accepted'] = True
        if kind == 'swift-entry':
            expression = '((const char *(*)(void *))xpc_type_get_name)(((void *(*)(void *))xpc_get_type)((void *)$x0))'
            options = lldb.SBExpressionOptions()
            options.SetLanguage(lldb.eLanguageTypeC)
            options.SetIgnoreBreakpoints(True)
            options.SetUnwindOnError(True)
            options.SetTimeoutInMicroSeconds(500000)
            result = frame.EvaluateExpression(expression, options)
            assert result.GetError().Success(), result.GetError().GetCString()
            summary = result.GetSummary()
            assert summary is not None
            name = json.loads(summary)
            row['public_xpc_type'] = name
            if phase in (1, 2):
                assert name == ('dictionary' if phase == 1 else 'error')
                Path(os.environ['OWNED_INGRESS_DIRECTORY'], 'phase' + str(phase)).write_text('native-entry-observed\n')
        return False
    except Exception as error:
        TRACE['error'] = 'entry: ' + repr(error)
        return True

def finish(debugger):
    process = debugger.GetSelectedTarget().GetProcess()
    TRACE['pid'] = process.GetProcessID()
    TRACE['process_state_before_finish'] = process.GetState()
    if process.GetState() != lldb.eStateExited:
        TRACE['owned_kill_error'] = process.Kill().GetCString()
    target=process.GetTarget()
    TRACE['breakpoints']=[dict(id=b.GetID(),hits=b.GetHitCount(),locations=b.GetNumLocations()) for b in target.breakpoint_iter()]
    TRACE['exit_status'] = process.GetExitStatus()
    Path(os.environ['OWNED_INGRESS_DIRECTORY'], 'debugger-trace.json').write_text(json.dumps(TRACE, indent=2) + '\n')

def __lldb_init_module(debugger, internal):
    target = debugger.GetSelectedTarget()
    expected = Path(os.environ['OWNED_INGRESS_EXECUTABLE']).resolve()
    assert Path(file_path(target.GetExecutable())).resolve() == expected
    contexts=target.FindFunctions('owned_debug_ready')
    assert contexts.GetSize()>=1
    function=contexts.GetContextAtIndex(0).GetFunction()
    assert function.IsValid()
    bp = target.BreakpointCreateBySBAddress(function.GetStartAddress())
    assert bp.IsValid() and bp.GetNumLocations() == 1
    bp.SetScriptCallbackFunction(__name__ + '.ready')
