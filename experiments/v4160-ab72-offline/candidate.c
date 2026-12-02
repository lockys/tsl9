/* Offline reconstruction; the external address is a diagnostic witness. */
#ifdef __cplusplus
extern "C" {
#endif
extern volatile unsigned char tsl9_ab72_data __attribute__((visibility("hidden")));
__attribute__((section(".text.tsl9_ab72"), used, noinline, aligned(2)))
unsigned int tsl9_ab72(void) { return tsl9_ab72_data; }
#ifdef __cplusplus
}
#endif
