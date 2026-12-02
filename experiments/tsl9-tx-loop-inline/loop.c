/* Offline fixed-address instruction study; not callable or flashable. */
__attribute__((naked, used, section(".text.loop")))
void tx_loop_study(void) {
    __asm__ volatile (
        ".option push\n" ".option rvc\n" ".option norelax\n"
        ".Lloop:\n"
        "slli a0, a1, 16\n" "c.srli a0, 16\n"
        ".insn b 0x63, 6, a0, s0, .Lcopy\n"
        "c.add a5, s0\n" "sb a4, 5(a5)\n"
        "addi a5, zero, 1062\n" "mul a5, a2, a5\n"
        "c.addi s0, 6\n" "c.slli a2, 2\n"
        "c.lwsp ra, 28(sp)\n" "c.lwsp s1, 20(sp)\n"
        "c.lwsp s2, 16(sp)\n" "c.lwsp s3, 12(sp)\n"
        "c.li a1, 1\n" "c.add a5, a3\n"
        "sh s0, 2(a5)\n" "sh zero, 4(a5)\n"
        "addi a5, gp, 148\n" "c.add a2, a5\n"
        "c.lwsp s0, 24(sp)\n" "lui a5, 0x40\n"
        "lw t1, 80(a5)\n" "lbu a0, 0(a2)\n"
        "c.addi16sp sp, 32\n" "c.jr t1\n"
        ".Lcopy:\n"
        "add a0, s1, a1\n" "lbu a0, 0(a0)\n"
        "add a6, a5, a1\n" "c.addi a1, 1\n"
        "c.add a4, a0\n" "sb a0, 5(a6)\n"
        "andi a4, a4, 255\n" ".insn cj 1, 5, .Lloop\n"
        ".option pop\n"
    );
}
