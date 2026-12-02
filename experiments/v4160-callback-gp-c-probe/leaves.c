#ifdef __cplusplus
extern "C" {
#endif
extern volatile unsigned char witness_8440 __attribute__((visibility("hidden")));
extern volatile unsigned char witness_b1b0 __attribute__((visibility("hidden")));
extern volatile unsigned char witness_fa2a __attribute__((visibility("hidden")));
extern volatile unsigned char witness_fa36 __attribute__((visibility("hidden")));

__attribute__((section(".leaf_8440"), used)) int leaf_8440(void) { return witness_8440; }
__attribute__((section(".leaf_b1b0"), used)) int leaf_b1b0(void) { return witness_b1b0; }
__attribute__((section(".leaf_fa2a"), used)) int leaf_fa2a(void) { return witness_fa2a; }
__attribute__((section(".leaf_fa36"), used)) int leaf_fa36(void) { return witness_fa36; }
#ifdef __cplusplus
}
#endif
