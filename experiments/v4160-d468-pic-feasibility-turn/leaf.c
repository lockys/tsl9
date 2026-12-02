#ifdef __cplusplus
extern "C" {
#endif
extern volatile unsigned short live_halfword __attribute__((visibility("hidden")));
__attribute__((section(".leaf"), noinline, visibility("default"))) unsigned short leaf(void) {
    return live_halfword;
}
#ifdef __cplusplus
}
#endif
