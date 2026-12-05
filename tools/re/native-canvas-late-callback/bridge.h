#include "../native-canvas-xpc-frame/bridge.h"
void owned_debug_ready(void);
void owned_debug_mark(unsigned phase);
unsigned owned_debug_connect(void);
unsigned owned_debug_send(void);
unsigned owned_debug_cancel_peer(void);
unsigned owned_debug_wait(unsigned phase);
void owned_debug_barrier(void);
unsigned owned_debug_capture(void *block);
unsigned owned_debug_direct_late(void);
