"""Selected execution path and host dependencies, independent of Apple target identity."""
import platform


def select_backend(requested,factory):
    if requested not in ['auto','portable','native']:raise ValueError('Choose auto, portable or native backend')
    if requested=='auto' and factory:
        raise ValueError('Native factories are reference-only; explicitly select --backend native. Auto never launches a native preview app.')
    selected='portable' if requested=='auto' else requested
    if selected=='portable' and factory:raise ValueError('Portable subset does not execute a native SwiftUI factory; remove --native-factory')
    if selected=='native' and not factory:raise ValueError('Native producer requires --native-factory')
    return selected


def describe_backend(factory,target,interactive,*,host=None):
    system=host if host is not None else platform.system()
    host_name='macos' if system=='Darwin' else system.lower()
    native=bool(factory)
    if not native:
        identifier='portable-subset';input_mode='none'
    elif target=='catalyst':
        identifier='catalyst-uikit';input_mode='catalyst-accessibility' if interactive else 'none'
    elif target=='ios':
        identifier='physical-ios';input_mode='none'
    elif target=='macos':
        identifier='macos-appkit' if interactive else 'macos-imagerenderer';input_mode='appkit-mouse' if interactive else 'none'
    else:raise ValueError('Unsupported native producer target')
    return dict(schema_version=1,backend=identifier,host_platform=host_name,
                execution_kind='native' if native else 'wasm',apple_target=target if native else None,
                requires_macos=native,uses_xcode_sdk=native,input_mode=input_mode,
                scaling_model='native-raster' if native else 'integer-raster-scaling',
                scope='selected-native-SwiftUI-factory' if native else 'bounded-primary-color-layers')


def require_host(contract):
    if contract['requires_macos'] and contract['host_platform']!='macos':
        raise ValueError(contract['backend']+' requires macOS and Apple SDK27+; --backend portable selects only the bounded WASM subset. Full portable SwiftUI is unfinished.')
