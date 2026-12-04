.text
.p2align 2
.globl _owned_make_image
_owned_make_image:
 stp x29,x30,[sp,#-48]!
 mov x29,sp
 stp x19,x20,[sp,#16]
 str x21,[sp,#32]
 mov x16,x0
 mov x20,x1
 mov x19,x2
 mov x21,xzr
 blr x16
 cbnz x21,Limage_error
 str x0,[x19]
 b Limage_done
Limage_error:
 str xzr,[x19]
Limage_done:
 mov x0,x21
 ldr x21,[sp,#32]
 ldp x19,x20,[sp,#16]
 ldp x29,x30,[sp],#48
 ret
