.text
.p2align 2
.globl _owned_async_bridge_descriptor
_owned_async_bridge_descriptor:
 adrp x0,_owned_async_adapter_descriptor@PAGE
 add x0,x0,_owned_async_adapter_descriptor@PAGEOFF
 ret

.p2align 2
_owned_async_method_adapter:
 mov x20,x0
 adrp x16,_owned_async_target@PAGE
 ldr x16,[x16,_owned_async_target@PAGEOFF]
 br x16

.data
.p2align 3
_owned_async_adapter_descriptor:
 .long _owned_async_method_adapter-_owned_async_adapter_descriptor
.globl _owned_async_adapter_context_size
_owned_async_adapter_context_size:
 .long 0
