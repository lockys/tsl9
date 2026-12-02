#ifdef __cplusplus
extern "C" {
#endif
#ifdef SIGNED_NEGATIVE
extern volatile signed char witness __attribute__((visibility("hidden")));
#else
extern volatile unsigned char witness __attribute__((visibility("hidden")));
#endif
__attribute__((section(".leaf"), used))
int get_witness(void) { return witness; }
#ifdef __cplusplus
}
#endif
