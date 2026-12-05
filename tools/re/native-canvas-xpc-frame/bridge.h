#include "../native-canvas-snapshot/bridge.h"
#import <Foundation/Foundation.h>
void *owned_swift_call(void *function,const void *arg0,const void *arg1,const void *context,void *result);
unsigned long owned_swift_scalar(void *function,const void *arg0,const void *arg1,const void *arg2,const void *arg3,const void *context);
unsigned long owned_object_size(const void *p);
unsigned long owned_class_size(const void *p);
void *owned_frame_peer_create(void);
void *owned_frame_uv_create(NSDictionary *input);
unsigned owned_frame_uv_qualify(void);
void *owned_frame_uv_initializer(void);
NSDictionary *owned_frame_peer_read(void);
unsigned owned_frame_peer_close(void);
void owned_frame_obj_release(const void *p);
