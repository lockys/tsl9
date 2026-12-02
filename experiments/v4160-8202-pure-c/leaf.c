/* V4.1.60: read the byte at the linked state address. */
extern volatile unsigned char state_byte __attribute__((visibility("hidden")));
#ifdef __cplusplus
extern "C"
#endif
__attribute__((used, noinline, aligned(2)))
unsigned int leaf_8202(void)
{
    return state_byte;
}
