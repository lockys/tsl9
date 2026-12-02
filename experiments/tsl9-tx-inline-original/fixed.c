/* Offline fixed-address probe, not callable. Offsets depend on placement. */
__attribute__((naked, used, section(".text.tx")))
void tx_block(void) {
    __asm__ volatile (
        ".option push\n"
        ".option norelax\n"
        ".set .Lreject, . + 44\n"
        "lhu a4, 150(gp)\n"
        "mv s2, a0\n"
        "mv s0, a3\n"
        "mv s1, a2\n"
        "mv s3, a1\n"
        "bne a4, a0, .Lreject\n"
        ".globl tx_gate2\n"
        "tx_gate2:\n"
        "lui a5, 0x10\n"
        "addi a5, a5, -2\n"
        "beq a4, a5, .Lreject\n"
        ".option pop\n"
    );
}
