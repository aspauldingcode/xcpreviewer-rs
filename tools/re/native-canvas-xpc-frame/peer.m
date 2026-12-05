#import <Foundation/Foundation.h>
#import <objc/runtime.h>
#import <xpc/xpc.h>
#include <unistd.h>
#include <assert.h>
static xpc_connection_t listener,client,remote;
static dispatch_queue_t queue;
static dispatch_semaphore_t received;
static NSData *data;
static unsigned peers,dictionaries,identity;
void *owned_frame_peer_create(void) {
    queue=dispatch_queue_create("org.xclibre.owned-frame-peer",DISPATCH_QUEUE_SERIAL);
    received=dispatch_semaphore_create(0);
    listener=xpc_connection_create(NULL,queue);if(!listener)return NULL;
    xpc_connection_set_event_handler(listener,^(xpc_object_t event){
        if(xpc_get_type(event)!=XPC_TYPE_CONNECTION)return;
        remote=event;peers++;
        xpc_connection_set_event_handler(remote,^(xpc_object_t message){
            if(xpc_get_type(message)!=XPC_TYPE_DICTIONARY)return;
            dictionaries++;identity=xpc_connection_get_pid(remote)==getpid();
            size_t n=0;const void *b=xpc_dictionary_get_data(message,"data",&n);
            data=b?[NSData dataWithBytes:b length:n]:nil;
            dispatch_semaphore_signal(received);
        });
        xpc_connection_activate(remote);
    });
    xpc_connection_activate(listener);
    xpc_endpoint_t endpoint=xpc_endpoint_create(listener);
    client=xpc_connection_create_from_endpoint(endpoint);if(!client)return NULL;
    xpc_connection_set_target_queue(client,queue);
    return (__bridge_retained void *)client;
}
unsigned long owned_class_size(const void *p){return class_getInstanceSize((__bridge Class)p);}
unsigned long owned_object_size(const void *p){return class_getInstanceSize(object_getClass((__bridge id)p));}
unsigned owned_frame_uv_qualify(void){
    Class c=NSClassFromString(@"UVPropertyList");Method m=class_getInstanceMethod(c,NSSelectorFromString(@"initWithDictionary:"));
    if(!m||method_getNumberOfArguments(m)!=3)return 0;
    char ret[32],arg[32];method_getReturnType(m,ret,sizeof(ret));method_getArgumentType(m,2,arg,sizeof(arg));
    return !strcmp(ret,"@")&&!strcmp(arg,"@");
}
void *owned_frame_uv_initializer(void){return (void *)method_getImplementation(class_getInstanceMethod(NSClassFromString(@"UVPropertyList"),NSSelectorFromString(@"initWithDictionary:")));}
void *owned_frame_uv_create(NSDictionary *input){
    if(!owned_frame_uv_qualify())return NULL;
    id object=[NSClassFromString(@"UVPropertyList") alloc];SEL sel=NSSelectorFromString(@"initWithDictionary:");
    NSInvocation *call=[NSInvocation invocationWithMethodSignature:[object methodSignatureForSelector:sel]];
    call.target=object;call.selector=sel;[call setArgument:&input atIndex:2];[call invoke];
    __unsafe_unretained id value=nil;[call getReturnValue:&value];return (__bridge_retained void *)value;
}
void owned_frame_obj_release(const void *p){if(p)CFBridgingRelease(p);}
NSDictionary *owned_frame_peer_read(void){
    long timed=dispatch_semaphore_wait(received,dispatch_time(DISPATCH_TIME_NOW,3*NSEC_PER_SEC));
    __block NSDictionary *result;
    dispatch_sync(queue,^{result=@{@"timed_out":@(timed!=0),@"peers":@(peers),@"dictionaries":@(dictionaries),@"same_process":@(identity),@"data":data?:[NSData data]};});
    return result;
}
unsigned owned_frame_peer_close(void){
    __block unsigned calls=0;
    dispatch_sync(queue,^{
        if(client){xpc_connection_cancel(client);client=nil;calls++;}
        if(remote){xpc_connection_cancel(remote);remote=nil;calls++;}
        if(listener){xpc_connection_cancel(listener);listener=nil;calls++;}
    });
    return calls;
}
