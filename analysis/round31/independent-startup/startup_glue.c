/* Compile-only startup-glue experiment; no linked firmware or physical ROM proof. */
#ifdef __cplusplus
extern "C" {
#endif
__attribute__((naked,noreturn,used,section(".text.startup_contract")))
void startup_contract(void) {
 __asm__ volatile(
 ".option push\n.option norelax\n"
 "la gp, __global_pointer$\n"
 "la sp, __stack_top\n"
 "la a0, __data_load\n"
 "la a1, __data_start\n"
 "la a2, __data_end\n"
 "bgeu a1, a2, 2f\n"
 "1: lw t0, 0(a0)\nsw t0, 0(a1)\naddi a0, a0, 4\naddi a1, a1, 4\nbltu a1, a2, 1b\n"
 "2: la a0, __bss_start\nla a1, __bss_end\nbgeu a0, a1, 4f\n"
 "3: sw zero, 0(a0)\naddi a0, a0, 4\nbltu a0, a1, 3b\n"
 "4: li t0, 31\ncsrw 0xbc0, t0\nli t0, 3\ncsrw 0x804, t0\n"
 "li t0, 0x1888\ncsrs mstatus, t0\n"
 "la t0, __trap_vector\nori t0, t0, 3\ncsrw mtvec, t0\n"
 "call __system_init\nla t0, __application_entry\ncsrw mepc, t0\nj __handoff\n"
 ".option pop\n");
}
#ifdef __cplusplus
}
#endif
