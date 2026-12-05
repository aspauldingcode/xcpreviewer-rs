#import <Foundation/Foundation.h>
#import <IOSurface/IOSurface.h>
#import <IOSurface/IOSurfaceObjC.h>
#import <CoreGraphics/CoreGraphics.h>
#import <objc/runtime.h>
#include <assert.h>
#include <string.h>
static unsigned releases;
unsigned owned_snapshot_initializer_qualify(void) {
    Method m=class_getInstanceMethod([IOSurface class],NSSelectorFromString(@"initWithSurfaceID:"));
    if(!m || method_getNumberOfArguments(m)!=3)return 0;
    char ret[32],arg[32];method_getReturnType(m,ret,sizeof(ret));method_getArgumentType(m,2,arg,sizeof(arg));
    return strcmp(ret,"@")==0 && strcmp(arg,"I")==0;
}
void *owned_snapshot_initializer_imp(void) {
    Method m=class_getInstanceMethod([IOSurface class],NSSelectorFromString(@"initWithSurfaceID:"));
    return m?(void *)method_getImplementation(m):NULL;
}
void *owned_snapshot_surface_create(void) {
    NSDictionary *p=@{(id)kIOSurfaceWidth:@3,(id)kIOSurfaceHeight:@2,(id)kIOSurfaceBytesPerElement:@4,(id)kIOSurfaceBytesPerRow:@64,(id)kIOSurfaceAllocSize:@4096,(id)kIOSurfacePixelFormat:@((uint32_t)0x42475241)};
    IOSurfaceRef s=IOSurfaceCreate((CFDictionaryRef)p);assert(s);
    assert(IOSurfaceGetWidth(s)==3 && IOSurfaceGetHeight(s)==2 && IOSurfaceGetBytesPerRow(s)==64 && IOSurfaceGetAllocSize(s)>=4096);
    assert(IOSurfaceLock(s,0,NULL)==kIOReturnSuccess);
    unsigned char *b=IOSurfaceGetBaseAddress(s);assert(b);memset(b,0xa7,IOSurfaceGetAllocSize(s));
    const unsigned char pixels[24]={0,0,255,255,0,128,0,128,64,0,0,64,0,0,0,0,12,20,30,80,255,255,255,255};
    for(unsigned y=0;y<2;y++){memset(b+y*64,0xd3+y,64);memcpy(b+y*64,pixels+y*12,12);}
    assert(IOSurfaceUnlock(s,0,NULL)==kIOReturnSuccess);return s;
}
unsigned owned_snapshot_surface_id(const void *p){return IOSurfaceGetID((IOSurfaceRef)p);}
void owned_snapshot_surface_overwrite(const void *p){IOSurfaceRef s=(IOSurfaceRef)p;assert(IOSurfaceLock(s,0,NULL)==kIOReturnSuccess);memset(IOSurfaceGetBaseAddress(s),0x19,IOSurfaceGetAllocSize(s));assert(IOSurfaceUnlock(s,0,NULL)==kIOReturnSuccess);}
void owned_snapshot_surface_release(const void *p){assert(p && !releases);CFRelease(p);releases++;}
unsigned owned_snapshot_surface_releases(void){return releases;}
unsigned owned_snapshot_draw(const void *p,void *bytes){
    CGImageRef image=(CGImageRef)p;CGColorSpaceRef cs=CGColorSpaceCreateWithName(kCGColorSpaceSRGB);if(!cs)return 0;
    memset(bytes,0xcd,56);CGContextRef ctx=CGBitmapContextCreate(bytes,3,2,8,20,cs,kCGBitmapByteOrder32Big|kCGImageAlphaPremultipliedLast);CGColorSpaceRelease(cs);if(!ctx)return 0;
    CGContextSetBlendMode(ctx,kCGBlendModeCopy);CGContextSetInterpolationQuality(ctx,kCGInterpolationNone);CGContextDrawImage(ctx,CGRectMake(0,0,3,2),image);CGContextRelease(ctx);return 1;
}
