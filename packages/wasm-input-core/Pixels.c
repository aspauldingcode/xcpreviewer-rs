// Original static storage only; all view and event behavior is in Input.swift.
static unsigned char storage[16384];
unsigned char *canvas_pixels(void) { return storage; }
unsigned canvas_capacity(void) { return sizeof(storage); }
