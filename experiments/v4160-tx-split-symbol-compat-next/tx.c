/* Fixed-PC offline instruction reconstruction; not a callable implementation. */
#ifdef __cplusplus
extern "C"
#endif
__attribute__((naked, used, section(".text.tx")))
void tx_study(void) {
    __asm__ volatile (
        ".option push\n" ".option rvc\n" ".option norelax\n"
        "addi a5, zero, 1039\n"
        ".insn b 0x63, 6, a5, a3, .Learly\n"
        "c.addi sp, -32\n" "c.swsp s0, 24(sp)\n" "c.swsp s1, 20(sp)\n"
        "c.swsp s2, 16(sp)\n" "c.swsp s3, 12(sp)\n" "c.swsp ra, 28(sp)\n"
        "lhu a4, 150(gp)\n" "c.mv s2, a0\n" "c.mv s0, a3\n"
        "c.mv s1, a2\n" "c.mv s3, a1\n"
        ".insn b 0x63, 1, a4, a0, .Lreject\n"
        "c.lui a5, 16\n" "c.addi a5, -2\n"
        ".insn b 0x63, 0, a4, a5, .Lreject\n"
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
        ".Lpcrel_tx_ram:\n"
        "auipc a3, %pcrel_hi(__tsl9v4160_data_2000b18c)\n"
        "addi a3, a3, %pcrel_lo(.Lpcrel_tx_ram)\n"
        "c.lui a4, 0xffff8\n" "xori a4, a4, -171\n"
        "andi a1, s0, 255\n" "c.addi a5, 6\n" "c.add a5, a3\n"
        "sh a4, 0(a5)\n" "sb a1, 4(a5)\n" "srli a4, s0, 8\n"
        "c.add a1, s3\n" "sb a4, 3(a5)\n" "c.add a4, a1\n"
        "sb s3, 2(a5)\n" "andi a4, a4, 255\n" "c.li a1, 0\n"
        ".Lloop:\n" "slli a0, a1, 16\n" "c.srli a0, 16\n"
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
        ".Lcopy:\n" "add a0, s1, a1\n" "lbu a0, 0(a0)\n"
        "add a6, a5, a1\n" "c.addi a1, 1\n"
        "c.add a4, a0\n" "sb a0, 5(a6)\n"
        "andi a4, a4, 255\n" ".insn cj 1, 5, .Lloop\n"
        ".Learly:\n" "c.jr ra\n"
        ".option pop\n"
    );
}

/* Split-aggregate function projections onto this single reconstructed section. */
#define TX_ALIAS(name, offset, length) \
    ".globl " #name "\n.type " #name ",@function\n" \
    ".set " #name ",tx_study+" #offset "\n.size " #name "," #length "\n"
__asm__(TX_ALIAS(tsl9_filter_external_8a56, 0, 8)
        TX_ALIAS(tsl9_transport_frame_8a5e, 8, 28)
        TX_ALIAS(tsl9_transport_first_8a7a, 36, 22)
        TX_ALIAS(tsl9_transport_first_result_8a90, 58, 6)
        TX_ALIAS(tsl9_transport_second_8a96, 64, 32)
        TX_ALIAS(tsl9_transport_second_result_8ab6, 96, 8)
        TX_ALIAS(tsl9_transport_reject_8abe, 104, 14)
        TX_ALIAS(tsl9_transport_select0_8acc, 118, 2)
        TX_ALIAS(tsl9_transport_pack_8ace, 120, 60)
        TX_ALIAS(tsl9_transport_test_8b0a, 180, 10)
        TX_ALIAS(tsl9_transport_finish_8b14, 190, 62)
        TX_ALIAS(tsl9_transport_copy_8b52, 252, 26)
        TX_ALIAS(tsl9_transport_bare_return_8b6c, 278, 2));
