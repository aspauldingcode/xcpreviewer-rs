#include <stdint.h>
#include <stddef.h>
extern uint32_t owned_async_adapter_context_size;
void *owned_async_target;
static unsigned closes, deinits;
unsigned owned_async_configure(const void *record, const void *expected_entry) {
    if (!record || !expected_entry) return 0;
    const int32_t displacement = *(const int32_t *)record;
    const uint32_t context_size = *((const uint32_t *)record + 1);
    const void *entry = (const char *)record + displacement;
    if (entry != expected_entry || context_size < 16 || context_size > 16384 || context_size % 8) return 0;
    owned_async_target = (void *)entry;
    owned_async_adapter_context_size = context_size;
    return 1;
}
unsigned owned_async_context_size(void) { return owned_async_adapter_context_size; }
void owned_async_token_closed(unsigned success) { deinits++; closes += success != 0; }
unsigned owned_async_token_closes(void) { return closes; }
unsigned owned_async_token_deinits(void) { return deinits; }
