#include <stdint.h>
uintptr_t owned_symbol_offset(void *symbol);
const char *owned_symbol_path(void *symbol);
unsigned owned_image_count(void);
const char *owned_image_path(unsigned index);
const unsigned char *owned_image_uuid(unsigned index);

void *canvas_create(void *function,void *metadata,const void *mode,const void *callsite);
void canvas_callsite(void *function,void *result);

void *canvas_call(void *fn,const void *a,const void *b,void *self,void *out);
void canvas_add(void *fn,void *self,void *callback,void *context,void *out);
void canvas_invalidate(void *fn,void *self,const void *callsite,uintptr_t trace);
void canvas_observer_callback(void);
