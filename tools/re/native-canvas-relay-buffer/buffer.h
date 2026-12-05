#include "../native-canvas-qualification/identity.h"
const char *owned_uv_initializer_encoding(void);
const void *owned_uv_initializer(void);
void *owned_uv_from_data(const void *bytes, unsigned long count);
void *owned_buffer_relay_address(void);
void owned_buffer_configure(const void *metadata, const void *get_case, const void *copy, const void *destroy);
const void *owned_buffer_pointer(void);
unsigned owned_buffer_count(void);
unsigned owned_buffer_case(void);
unsigned owned_buffer_destructions(void);
unsigned owned_buffer_present(void);
void owned_buffer_release(void);
void owned_buffer_oneway(void *function, const void *uv, const void *metadata, const void *receiver);
void owned_buffer_destroy_receiver(void *function, const void *receiver, const void *metadata);
void *owned_buffer_getter(void *function, const void *self, void *output);
