#import <Foundation/Foundation.h>
#import <objc/runtime.h>
#include <xpc/xpc.h>
#include <dlfcn.h>
#include <string.h>

static Class carrierClass(void) {
    const char *path = "/System/Library/PrivateFrameworks/PreviewsServices.framework/Versions/A/PreviewsServices";
    NSCAssert(dlopen(path, RTLD_NOW | RTLD_LOCAL), @"load current services image");
    Class cls = NSClassFromString(@"UVPropertyList");
    NSCAssert(cls && !strcmp(class_getImageName(cls), path), @"current class image");
    return cls;
}

const char *owned_uv_initializer_encoding(void) {
    Method method = class_getInstanceMethod(carrierClass(), sel_registerName("initWithXpcDictionary:"));
    return method ? method_getTypeEncoding(method) : "missing";
}

const void *owned_uv_initializer(void) {
    return (const void *)method_getImplementation(class_getInstanceMethod(carrierClass(), sel_registerName("initWithXpcDictionary:")));
}

void *owned_uv_from_data(const void *bytes, unsigned long count) {
    Class cls = carrierClass();
    SEL selector = sel_registerName("initWithXpcDictionary:");
    NSCAssert(!strcmp(owned_uv_initializer_encoding(), "@24@0:8@16"), @"initializer signature");
    xpc_object_t message = xpc_dictionary_create(NULL, NULL, 0);
    xpc_dictionary_set_data(message, "data", bytes, count);
    // Owned XPC value only: no endpoint, connection, transport or listener.
    id target = [cls alloc];
    NSInvocation *call = [NSInvocation invocationWithMethodSignature:[target methodSignatureForSelector:selector]];
    [call setTarget:target];
    [call setSelector:selector];
    [call setArgument:&message atIndex:2];
    [call invoke];
    id value = nil;
    [call getReturnValue:&value];
    xpc_release(message);
    return value; // init's +1 ownership transfers to the Swift caller.
}
