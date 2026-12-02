#if !defined(__riscv) || __riscv_xlen != 32
#error RV32 offline experiment only
#endif
#ifdef __cplusplus
extern "C" {
#endif
extern volatile unsigned char state_byte __attribute__((visibility("hidden")));
__attribute__((used,noinline,aligned(2))) unsigned int tsl9_state_leaf_entry_a968(void)
{
    return state_byte != 0;
}
#ifdef __cplusplus
}
#endif
