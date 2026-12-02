/* Offline original-address study, not a callable function. */
__attribute__((naked, used, section(".text.prefix")))
void tx_prefix_study(void) {
    __asm__ volatile (
        ".option push\n" ".option rvc\n" ".option norelax\n"
        "lui a5, 0x40\n" "lw a5, 316(a5)\n"
        "addi a1, gp, 128\n" "c.jalr a5\n" "c.li a5, 1\n"
        ".insn b 0x63, 0, a0, a5, .Lfirst\n"
        ".Lreject:\n" "lhu a5, 154(gp)\n"
        ".insn b 0x63, 1, a5, s2, .Lreturn\n"
        "c.lui a5, 16\n" "c.addi a5, -2\n"
        ".insn b 0x63, 0, s2, a5, .Lreturn\n"
        "lui a5, 0x40\n" "lw a5, 316(a5)\n"
        "addi a1, gp, 128\n" "c.mv a0, s2\n" "c.jalr a5\n"
        "c.li a5, 1\n" "c.li a2, 1\n"
        ".insn b 0x63, 0, a0, a5, .Lprepare\n"
        ".Lreturn:\n" "c.lwsp ra, 28(sp)\n" "c.lwsp s0, 24(sp)\n"
        "c.lwsp s1, 20(sp)\n" "c.lwsp s2, 16(sp)\n"
        "c.lwsp s3, 12(sp)\n" "c.addi16sp sp, 32\n" "c.jr ra\n"
        ".Lfirst:\n" "c.li a2, 0\n" ".Lprepare:\n"
        "addi a5, zero, 1062\n" "mul a5, a2, a5\n"
        "auipc a3, 0x20002\n" "addi a3, a3, 1718\n"
        "c.lui a4, 0xffff8\n" "xori a4, a4, -171\n"
        "andi a1, s0, 255\n" "c.addi a5, 6\n" "c.add a5, a3\n"
        "sh a4, 0(a5)\n" "sb a1, 4(a5)\n" "srli a4, s0, 8\n"
        "c.add a1, s3\n" "sb a4, 3(a5)\n" "c.add a4, a1\n"
        "sb s3, 2(a5)\n" "andi a4, a4, 255\n" "c.li a1, 0\n"
        ".option pop\n"
    );
}
