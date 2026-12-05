#include <assert.h>
#include <stdint.h>
#include <stdlib.h>

extern void owned_buffer_relay(void);
static const void *metadata;
static unsigned (*get_case)(const void *, const void *);
static void *(*copy_value)(void *, const void *, const void *);
static void (*destroy_value)(void *, const void *);
static void *owned;
static unsigned calls, destructions;

void *owned_buffer_relay_address(void) { return (void *)&owned_buffer_relay; }
void owned_buffer_configure(const void *type, const void *tag, const void *copy, const void *destroy) {
    assert(type && tag && copy && destroy && !owned && !calls);
    metadata = type;
    get_case = tag;
    copy_value = copy;
    destroy_value = destroy;
}
void owned_buffer_record(const void *value, const void *reply, const void *context) {
    assert(value && reply && !context && !owned && calls < 3);
    assert(((const uint8_t *)value)[16] == 1 && get_case(value, metadata) == 1);
    owned = calloc(1, 24);
    assert(owned && owned != value);
    void *initialized = copy_value(owned, value, metadata);
    assert(initialized == owned);
    assert(get_case(owned, metadata) == 1);
    calls++;
}
const void *owned_buffer_pointer(void) { assert(owned); return owned; }
unsigned owned_buffer_count(void) { return calls; }
unsigned owned_buffer_case(void) { assert(owned); return get_case(owned, metadata); }
unsigned owned_buffer_destructions(void) { return destructions; }
unsigned owned_buffer_present(void) { return owned != NULL; }
void owned_buffer_release(void) {
    assert(owned);
    destroy_value(owned, metadata);
    free(owned);
    owned = NULL;
    destructions++;
}
