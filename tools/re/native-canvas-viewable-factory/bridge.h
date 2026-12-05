#include "../native-canvas-qualification/identity.h"
void *owned_view_surface_create(void);
unsigned owned_view_surface_id(const void *surface);
void owned_view_surface_release(const void *surface);
unsigned owned_view_surface_releases(void);
unsigned owned_view_id(void *function, const void *self);
void owned_view_geometry(void *function, const void *self, void *output);
void owned_view_size(void *function, const void *self, double *output);
double owned_view_double(void *function, const void *self);
