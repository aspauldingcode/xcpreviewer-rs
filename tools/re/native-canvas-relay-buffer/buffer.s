.text
.p2align 2
.globl _owned_buffer_relay
_owned_buffer_relay:
 mov x2,x20
 b _owned_buffer_record

.p2align 2
.globl _owned_buffer_oneway
_owned_buffer_oneway:
 stp x29,x30,[sp,#-32]!
 mov x29,sp
 stp x20,x21,[sp,#16]
 mov x16,x0
 mov x0,x1
 mov x1,x2
 mov x20,x3
 mov x21,xzr
 blr x16
 ldp x20,x21,[sp,#16]
 ldp x29,x30,[sp],#32
 ret

.p2align 2
.globl _owned_buffer_destroy_receiver
_owned_buffer_destroy_receiver:
 stp x29,x30,[sp,#-32]!
 mov x29,sp
 stp x20,x21,[sp,#16]
 mov x16,x0
 mov x0,x1
 mov x1,x2
 mov x20,xzr
 mov x21,xzr
 blr x16
 ldp x20,x21,[sp,#16]
 ldp x29,x30,[sp],#32
 ret

.p2align 2
.globl _owned_buffer_getter
_owned_buffer_getter:
 stp x29,x30,[sp,#-32]!
 mov x29,sp
 stp x20,x21,[sp,#16]
 mov x16,x0
 mov x20,x1
 mov x8,x2
 mov x21,xzr
 blr x16
 mov x0,x21
 ldp x20,x21,[sp,#16]
 ldp x29,x30,[sp],#32
 ret
