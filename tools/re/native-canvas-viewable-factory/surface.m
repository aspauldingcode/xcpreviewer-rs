#import <Foundation/Foundation.h>
#import <IOSurface/IOSurface.h>
#include <assert.h>
static unsigned releases;
void *owned_view_surface_create(void) {
    NSDictionary *properties = @{(id)kIOSurfaceWidth:@6, (id)kIOSurfaceHeight:@4,
        (id)kIOSurfaceBytesPerElement:@4, (id)kIOSurfaceBytesPerRow:@64,
        (id)kIOSurfaceAllocSize:@4096, (id)kIOSurfacePixelFormat:@((uint32_t)0x42475241)};
    IOSurfaceRef value = IOSurfaceCreate((CFDictionaryRef)properties);
    assert(value && IOSurfaceGetWidth(value) == 6 && IOSurfaceGetHeight(value) == 4);
    return value; // Create-rule reference, exclusively owned by this helper.
}
unsigned owned_view_surface_id(const void *value) { assert(value); return IOSurfaceGetID((IOSurfaceRef)value); }
void owned_view_surface_release(const void *value) { assert(value && !releases); CFRelease(value); releases++; }
unsigned owned_view_surface_releases(void) { return releases; }
