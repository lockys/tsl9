#ifdef __cplusplus
extern "C" {
#endif
#define HIDDEN
/* Linker-defined byte witnesses; no inline assembly or encoded instructions. */
#if defined(HIDDEN)
#define VIS __attribute__((visibility("hidden")))
#else
#define VIS
#endif
extern unsigned char address_witness VIS;



__attribute__((section(".leaf_d190"), used))
unsigned char *tsl9_state_leaf_entry_d190(void) {
#ifdef BAD_SEMANTICS
    return &address_witness + 1;
#else
    return &address_witness;
#endif
}

#ifdef __cplusplus
}
#endif
