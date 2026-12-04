#include <stdint.h>
uintptr_t owned_symbol_offset(void *symbol);
const char *owned_symbol_path(void *symbol);
unsigned owned_image_count(void);
const char *owned_image_path(unsigned index);
const unsigned char *owned_image_uuid(unsigned index);

void *owned_encode_value(void *function,const void *self,void *result);
