.text
.p2align 2
.globl _owned_view_id
_owned_view_id:
 stp x29,x30,[sp,#-32]!
 mov x29,sp
 stp x20,x21,[sp,#16]
 mov x16,x0
 mov x20,x1
 mov x21,xzr
 blr x16
 ldp x20,x21,[sp,#16]
 ldp x29,x30,[sp],#32
 ret

.p2align 2
.globl _owned_view_geometry
_owned_view_geometry:
 stp x29,x30,[sp,#-32]!
 mov x29,sp
 stp x20,x21,[sp,#16]
 mov x16,x0
 mov x20,x1
 mov x8,x2
 mov x21,xzr
 blr x16
 ldp x20,x21,[sp,#16]
 ldp x29,x30,[sp],#32
 ret

.p2align 2
.globl _owned_view_size
_owned_view_size:
 stp x29,x30,[sp,#-48]!
 mov x29,sp
 stp x19,x20,[sp,#16]
 str x21,[sp,#32]
 mov x16,x0
 mov x20,x1
 mov x19,x2
 mov x21,xzr
 blr x16
 stp d0,d1,[x19]
 ldr x21,[sp,#32]
 ldp x19,x20,[sp,#16]
 ldp x29,x30,[sp],#48
 ret

.p2align 2
.globl _owned_view_double
_owned_view_double:
 stp x29,x30,[sp,#-32]!
 mov x29,sp
 stp x20,x21,[sp,#16]
 mov x16,x0
 mov x20,x1
 mov x21,xzr
 blr x16
 ldp x20,x21,[sp,#16]
 ldp x29,x30,[sp],#32
 ret
