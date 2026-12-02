/* Independent C reconstruction of src/native/receive/state_leaf_reads.c:a968. */
extern volatile unsigned char state_byte __attribute__((visibility("hidden")));
__attribute__((used, noinline, aligned(2)))
unsigned int leaf_a968(void)
{
    return state_byte != 0;
}
