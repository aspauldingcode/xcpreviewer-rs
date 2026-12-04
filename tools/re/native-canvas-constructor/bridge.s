.text
.globl _canvas_create
.p2align 2
_canvas_create:
 stp x29,x30,[sp,#-32]!
 mov x29,sp
 stp x20,x21,[sp,#16]
 mov x16,x0
 mov x20,x1
 mov x0,xzr
 mov x1,xzr
 mov x21,xzr
 blr x16
 ldp x20,x21,[sp,#16]
 ldp x29,x30,[sp],#32
 ret
.globl _canvas_callsite
.p2align 2
_canvas_callsite:
 stp x29,x30,[sp,#-32]!
 mov x29,sp
 stp x20,x21,[sp,#16]
 mov x16,x0
 mov x8,x1
 mov x20,xzr
 mov x21,xzr
 adrp x0,Lowned_name@PAGE
 add x0,x0,Lowned_name@PAGEOFF
 mov x1,#5
 mov x2,#2
 mov x3,#1
 mov x4,#1
 mov x5,x0
 mov x6,#5
 mov x7,#2
 blr x16
 ldp x20,x21,[sp,#16]
 ldp x29,x30,[sp],#32
 ret
.section __TEXT,__cstring,cstring_literals
Lowned_name:
.asciz "owned"
