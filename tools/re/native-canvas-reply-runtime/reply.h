#include "../native-canvas-qualification/identity.h"
const char *owned_uv_initializer_encoding(void);
const void *owned_uv_initializer(void);
void *owned_uv_from_data(const void *bytes, unsigned long count);
void *owned_reply_relay_address(void);
void *owned_reply_encoded_address(void);
void owned_reply_configure(const void *lazy_metadata, const void *get_case, const void *reply_metadata,
                           const void *get_tag, const void *copy, const void *destroy);
void owned_reply_expect_context(const void *context);
unsigned owned_reply_captures(void);
unsigned owned_reply_present(void);
unsigned owned_reply_destructions(void);
unsigned owned_reply_callbacks(void);
unsigned owned_reply_context_match(void);
unsigned owned_reply_payload_present(void);
unsigned owned_reply_error_present(void);
unsigned owned_reply_empty_dictionary(void);
unsigned owned_reply_carrier_identity(void);
const void *owned_reply_pointer(void);
void owned_reply_release(void);
void owned_reply_receive(void *function, const void *uv, const void *handler, const void *handler_context,
                         const void *metadata, const void *receiver);
void owned_reply_destroy_receiver(void *function, const void *receiver, const void *metadata);
void owned_reply_callsite(void *function, void *output);
void owned_reply_unit(void *function, const void *reply, const void *callsite);
