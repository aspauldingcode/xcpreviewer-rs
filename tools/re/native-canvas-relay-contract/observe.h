#include "../native-canvas-qualification/identity.h"
const char *owned_uv_initializer_encoding(void);
const void *owned_uv_initializer(void);
void *owned_uv_from_data(const void *bytes, unsigned long count);
void *owned_scalar_relay_address(void);
void owned_scalar_configure(const void *metadata, const void *get_case);
unsigned owned_scalar_count(void);
unsigned owned_scalar_case(unsigned index);
unsigned owned_scalar_tag(unsigned index);
void owned_scalar_oneway(void *function, const void *uv, const void *metadata, const void *receiver);
void owned_scalar_destroy(void *function, const void *receiver, const void *metadata);
