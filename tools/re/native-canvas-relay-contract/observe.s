.text
.p2align 2
.globl _owned_scalar_relay
_owned_scalar_relay:
 mov x2,x20
 b _owned_scalar_record

.p2align 2
.globl _owned_scalar_oneway
_owned_scalar_oneway:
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
.globl _owned_scalar_destroy
_owned_scalar_destroy:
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
