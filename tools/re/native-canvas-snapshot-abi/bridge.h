#include "../native-canvas-qualification/identity.h"
const void *owned_async_bridge_descriptor(void);
unsigned owned_async_configure(const void *descriptor, const void *expected_entry);
unsigned owned_async_context_size(void);
void owned_async_token_closed(unsigned success);
unsigned owned_async_token_closes(void);
unsigned owned_async_token_deinits(void);
