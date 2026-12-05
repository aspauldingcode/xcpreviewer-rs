.text
.p2align 2
.globl _owned_reply_relay
_owned_reply_relay:
 mov x2,x20
 b _owned_reply_record

.p2align 2
.globl _owned_reply_encoded
_owned_reply_encoded:
 mov x2,x20
 b _owned_reply_encoded_record

.p2align 2
.globl _owned_reply_receive
_owned_reply_receive:
 stp x29,x30,[sp,#-32]!
 mov x29,sp
 stp x20,x21,[sp,#16]
 mov x16,x0
 mov x0,x1
 mov x1,x2
 mov x2,x3
 mov x3,x4
 mov x20,x5
 mov x21,xzr
 blr x16
 ldp x20,x21,[sp,#16]
 ldp x29,x30,[sp],#32
 ret

.p2align 2
.globl _owned_reply_destroy_receiver
_owned_reply_destroy_receiver:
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
.globl _owned_reply_unit
_owned_reply_unit:
 stp x29,x30,[sp,#-32]!
 mov x29,sp
 stp x20,x21,[sp,#16]
 mov x16,x0
 mov x20,x1
 mov x0,x2
 mov x21,xzr
 blr x16
 ldp x20,x21,[sp,#16]
 ldp x29,x30,[sp],#32
 ret

.p2align 2
.globl _owned_reply_callsite
_owned_reply_callsite:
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
