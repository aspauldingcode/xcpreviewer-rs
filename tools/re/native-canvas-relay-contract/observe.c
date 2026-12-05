#include <assert.h>
#include <stdint.h>
#include <stddef.h>

extern void owned_scalar_relay(void);
static const void *lazy_metadata;
static unsigned (*get_case)(const void *, const void *);
static unsigned count, cases[3], tags[3];
void *owned_scalar_relay_address(void) { return (void *)&owned_scalar_relay; }
void owned_scalar_configure(const void *metadata, const void *function) {
    assert(metadata && function && !count);
    lazy_metadata = metadata;
    get_case = function;
}
void owned_scalar_record(const void *value, const void *reply, const void *context) {
    assert(value && reply && !context && count < 3);
    // Observe only the borrowed discriminant. No value copy, retain or reflection.
    tags[count] = ((const uint8_t *)value)[16];
    cases[count] = get_case(value, lazy_metadata);
    count++;
}
unsigned owned_scalar_count(void) { return count; }
unsigned owned_scalar_case(unsigned index) { assert(index < count); return cases[index]; }
unsigned owned_scalar_tag(unsigned index) { assert(index < count); return tags[index]; }
