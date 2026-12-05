#import <Foundation/Foundation.h>
#import <objc/runtime.h>
#include <assert.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>

extern void owned_reply_relay(void);
extern void owned_reply_encoded(void);
static const void *lazy_metadata, *reply_metadata, *expected_context;
static unsigned (*get_case)(const void *, const void *);
static unsigned (*get_tag)(const void *, unsigned, const void *);
static void *(*copy_value)(void *, const void *, const void *);
static void (*destroy_value)(void *, const void *);
static void *owned;
static unsigned captures, destructions, callbacks, context_match, payload_present, error_present, dictionary_empty, carrier_identity;

void *owned_reply_relay_address(void) { return (void *)&owned_reply_relay; }
void *owned_reply_encoded_address(void) { return (void *)&owned_reply_encoded; }
void owned_reply_configure(const void *lazy, const void *tag, const void *reply, const void *optional_tag, const void *copy, const void *destroy) {
    assert(lazy && tag && reply && optional_tag && copy && destroy && !owned && !captures);
    lazy_metadata = lazy; reply_metadata = reply; get_case = tag; get_tag = optional_tag;
    copy_value = copy; destroy_value = destroy;
}
void owned_reply_expect_context(const void *context) { assert(context && !expected_context); expected_context = context; }
void owned_reply_record(const void *value, const void *reply, const void *context) {
    assert(value && reply && !context && !owned && !captures);
    assert(((const uint8_t *)value)[16] == 1 && get_case(value, lazy_metadata) == 1);
    assert(get_tag(reply, 1, reply_metadata) == 0);
    owned = calloc(1, 24);
    assert(owned && owned != reply);
    void *initialized = copy_value(owned, reply, reply_metadata);
    assert(initialized == owned && get_tag(owned, 1, reply_metadata) == 0);
    captures++;
}
void owned_reply_encoded_record(const void *payload, const void *error, const void *context) {
    assert(!callbacks);
    context_match = context == expected_context;
    payload_present = payload != NULL; error_present = error != NULL;
    if (payload) {
        id value = (id)payload;
        const char *path = class_getImageName([value class]);
        carrier_identity = path && !strcmp(path, "/System/Library/PrivateFrameworks/PreviewsServices.framework/Versions/A/PreviewsServices");
        assert(carrier_identity);
        SEL selector = sel_registerName("dictionary");
        Method method = class_getInstanceMethod([value class], selector);
        assert(method && !strcmp(method_getTypeEncoding(method), "@16@0:8"));
        NSInvocation *call = [NSInvocation invocationWithMethodSignature:[value methodSignatureForSelector:selector]];
        [call setTarget:value]; [call setSelector:selector]; [call invoke];
        id dictionary = nil; [call getReturnValue:&dictionary];
        dictionary_empty = [dictionary isKindOfClass:[NSDictionary class]] && [dictionary count] == 0;
    }
    callbacks++;
}
unsigned owned_reply_captures(void) { return captures; }
unsigned owned_reply_present(void) { return owned != NULL; }
unsigned owned_reply_destructions(void) { return destructions; }
unsigned owned_reply_callbacks(void) { return callbacks; }
unsigned owned_reply_context_match(void) { return context_match; }
unsigned owned_reply_payload_present(void) { return payload_present; }
unsigned owned_reply_error_present(void) { return error_present; }
unsigned owned_reply_empty_dictionary(void) { return dictionary_empty; }
unsigned owned_reply_carrier_identity(void) { return carrier_identity; }
const void *owned_reply_pointer(void) { assert(owned); return owned; }
void owned_reply_release(void) {
    assert(owned);
    destroy_value(owned, reply_metadata);
    free(owned); owned = NULL; destructions++;
}
