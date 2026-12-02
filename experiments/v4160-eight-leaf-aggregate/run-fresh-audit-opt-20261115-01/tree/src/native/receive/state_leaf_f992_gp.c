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
extern volatile unsigned char load_witness VIS;

__attribute__((section(".leaf_f992"), used))
unsigned tsl9_state_leaf_entry_f992(void) {
#ifdef BAD_SEMANTICS
    return (signed char)load_witness;
#else
    return load_witness;
#endif
}



#ifdef __cplusplus
}
#endif
