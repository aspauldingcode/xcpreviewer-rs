#include "../native-canvas-snapshot-abi/bridge.h"
void *owned_snapshot_surface_create(void);
unsigned owned_snapshot_surface_id(const void *);
void owned_snapshot_surface_overwrite(const void *);
void owned_snapshot_surface_release(const void *);
unsigned owned_snapshot_surface_releases(void);
unsigned owned_snapshot_initializer_qualify(void);
void *owned_snapshot_initializer_imp(void);
unsigned owned_snapshot_draw(const void *image, void *bytes);
