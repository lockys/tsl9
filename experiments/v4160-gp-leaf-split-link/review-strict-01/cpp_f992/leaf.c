/* Linker-defined byte witnesses; no inline assembly or encoded instructions. */
#if defined(HIDDEN)
#define VIS __attribute__((visibility("hidden")))
#else
#define VIS
#endif
extern volatile unsigned char load_witness VIS;
extern unsigned char address_witness VIS;

__attribute__((section(".leaf_f992"), used))
unsigned read_byte(void) {
#ifdef BAD_SEMANTICS
    return (signed char)load_witness;
#else
    return load_witness;
#endif
}

__attribute__((section(".leaf_d190"), used))
unsigned char *get_address(void) {
#ifdef BAD_SEMANTICS
    return &address_witness + 1;
#else
    return &address_witness;
#endif
}
