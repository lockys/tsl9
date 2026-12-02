#include "target_service_dispatch.h"
#if !defined(__riscv) || __riscv_xlen != 32
#error "RV32 original-register entry required; never execute on host."
#endif
#define TSL9_NATIVE __attribute__((naked,noinline,used))
/* Fixed V4.1.00 code and one admitted253-word relative table only.
 * Preserve raw32 input/registers, conditional state,207 direct calls/tails,
 * all171 local case targets and repeated253 ordinals. No fallback handlers,
 * numeric absolute provider bindings, data allocation or hardware proof. */
#ifdef __cplusplus
extern "C" {
#endif
extern void tsl9_internal_rf_enabled_843a(void);
extern void tsl9_runtime_unported_8e64(void);
extern void tsl9_internal_scheduler_register_9102(void);
extern void tsl9_runtime_unported_9432(void);
extern void tsl9_event_reference_94e6(void);
extern void tsl9_runtime_unported_952c(void);
extern void tsl9_runtime_unported_959a(void);
extern void tsl9_event_reference_95ec(void);
extern void tsl9_runtime_unported_9636(void);
extern void tsl9_runtime_unported_9680(void);
extern void tsl9_runtime_unported_971a(void);
extern void tsl9_internal_timer_mode_9770(void);
extern void tsl9_runtime_unported_a5d0(void);
extern void tsl9_runtime_unported_ab12(void);
extern void tsl9_runtime_unported_ab2a(void);
extern void tsl9_runtime_unported_af86(void);
extern void tsl9_runtime_unported_afc0(void);
extern void tsl9_runtime_unported_b03e(void);
extern void tsl9_runtime_unported_b39c(void);
extern void tsl9_runtime_unported_b3ae(void);
extern void tsl9_runtime_unported_b3be(void);
extern void tsl9_runtime_unported_b3de(void);
extern void tsl9_runtime_unported_b57e(void);
extern void tsl9_runtime_unported_bb88(void);
extern void tsl9_runtime_unported_bb9c(void);
extern void tsl9_runtime_unported_bbcc(void);
extern void tsl9_runtime_unported_bbec(void);
extern void tsl9_runtime_unported_bbf6(void);
extern void tsl9_runtime_unported_bc00(void);
extern void tsl9_runtime_unported_c1f6(void);
extern void tsl9_runtime_unported_c248(void);
extern void tsl9_runtime_unported_cacc(void);
extern void tsl9_runtime_unported_cae2(void);
extern void tsl9_runtime_unported_caec(void);
extern void tsl9_runtime_unported_caf6(void);
extern void tsl9_runtime_unported_cbae(void);
extern void tsl9_runtime_unported_cbca(void);
extern void tsl9_runtime_unported_cce6(void);
extern void tsl9_runtime_unported_ceb0(void);
extern void tsl9_runtime_unported_ceda(void);
extern void tsl9_runtime_unported_d148(void);
extern void tsl9_runtime_unported_d16e(void);
extern void tsl9_runtime_unported_d22a(void);
extern void tsl9_runtime_unported_d24c(void);
extern void tsl9_runtime_unported_d4f2(void);
extern void tsl9_runtime_unported_dd2a(void);
extern void tsl9_runtime_unported_dd76(void);
extern void tsl9_runtime_unported_decc(void);
extern void tsl9_runtime_unported_ded2(void);
extern void tsl9_runtime_unported_e030(void);
extern void tsl9_runtime_unported_ee30(void);
extern void tsl9_runtime_unported_eed0(void);
extern void tsl9_runtime_unported_ef80(void);
extern void tsl9_runtime_unported_f4e4(void);
extern void tsl9_runtime_unported_f4f0(void);
extern void tsl9_runtime_unported_f526(void);
extern void tsl9_runtime_unported_f532(void);
extern void tsl9_runtime_unported_f53c(void);
extern void tsl9_runtime_unported_f564(void);
extern void tsl9_runtime_unported_f56e(void);
extern void tsl9_runtime_unported_f596(void);
extern void tsl9_runtime_unported_f5a0(void);
extern void tsl9_runtime_unported_f5c8(void);
extern void tsl9_runtime_unported_f5d2(void);
extern void tsl9_runtime_unported_f5fa(void);
extern void tsl9_runtime_unported_f604(void);
extern void tsl9_runtime_unported_f640(void);
extern void tsl9_runtime_unported_f64a(void);
extern void tsl9_runtime_unported_f686(void);
extern void tsl9_runtime_unported_f690(void);
extern void tsl9_runtime_unported_f6a0(void);
extern void tsl9_runtime_unported_f6b4(void);
extern void tsl9_runtime_unported_f6be(void);
extern void tsl9_runtime_unported_f6cc(void);
extern void tsl9_runtime_unported_f6d6(void);
extern void tsl9_runtime_unported_f832(void);
extern void tsl9_runtime_unported_f848(void);
extern void tsl9_runtime_unported_f84e(void);
extern void tsl9_runtime_unported_f8da(void);
extern void tsl9_runtime_unported_f8e0(void);
extern void tsl9_runtime_unported_f8e6(void);
extern void tsl9_runtime_unported_f8ec(void);
extern void tsl9_runtime_unported_f99c(void);
extern void tsl9_runtime_unported_f9a8(void);
extern void tsl9_runtime_unported_fc22(void);
extern void tsl9_runtime_unported_fcac(void);
extern void tsl9_runtime_unported_fcbe(void);
extern void tsl9_internal_settings_write_12f58(void);
extern void tsl9_runtime_unported_152da(void);
extern void tsl9_internal_rf_control_17048(void);
extern void tsl9_runtime_unported_17dfa(void);
extern void tsl9_runtime_unported_17edc(void);
extern void tsl9_runtime_unported_17f9a(void);
extern void tsl9_runtime_unported_17fb4(void);
extern const unsigned char tsl9_service_reference_99c6[];
extern const unsigned char tsl9_service_reference_152d2[];
#ifdef __cplusplus
}
#endif

__asm__(
    ".pushsection .rodata.tsl9_service_table_1a378,\"a\",@progbits\n"
    ".balign 4\n"
    ".local tsl9_service_table_1a378\n"
    ".type tsl9_service_table_1a378,@object\n"
    "tsl9_service_table_1a378:\n"
    ".word .Lservice63_15378_153fe - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_15414 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_1542a - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_15442 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_1545a - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_15470 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_15486 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_1549e - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_154b4 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_154c2 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_154d2 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_154e2 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_154f2 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_15502 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_15502 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_15502 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_15502 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_15518 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_15546 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_15558 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_15586 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_155a0 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_155b0 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_155c0 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_155ce - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_155e8 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_155f6 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_15606 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_15616 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_15626 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_15640 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_1565a - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_1565a - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_1566a - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_1567a - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_15694 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_156a4 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_1553a - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_1553a - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_156b4 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_156c2 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_156d0 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_156de - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_156f8 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_15712 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_15722 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_15732 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_15744 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_15756 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_15768 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_1577a - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_1578c - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_1579e - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_157b0 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_157c2 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_157d4 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_157e6 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_15802 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_15814 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_15826 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_1583e - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_1584e - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_1585e - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_158a0 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_158c6 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_158de - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_158de - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_158de - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_158de - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_158f8 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_15912 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_15922 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_15932 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_1594c - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_1595c - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_1553a - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_1553a - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_1596c - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_15980 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_15994 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_159a4 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_159b4 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_159c8 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_159dc - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_159ec - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_159ec - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_159ec - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_159ec - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_159ec - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_15a06 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_15a20 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_15a3c - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_15a58 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_15a74 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_15a90 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_15aac - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_15ac8 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_15ada - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_15aec - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_15afa - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_15b0a - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_15b1a - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_1553a - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_15b2a - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_15b48 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_15b58 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_15b68 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_15b7a - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_15b8c - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_15b9e - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_15bb0 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_15bc2 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_15bdc - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_15bec - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_15bfc - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_15c16 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_15c26 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_15c36 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_15c46 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_15c56 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_1553a - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_15c64 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_15c74 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_15c84 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_15c94 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_15ca4 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_15cb4 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_15cc4 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_15cd4 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_15ce4 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_15cf4 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_15d04 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_15d14 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_15d24 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_15d34 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_15d44 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_15d5e - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_15d6e - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_15d7e - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_15d8c - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_15d9c - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_15dac - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_15dbc - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_15dcc - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_15ddc - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_15dfc - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_15e0c - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_15e1c - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_15e2c - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_15e3c - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_15e56 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_15e66 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_15e76 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_15e86 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_15e96 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_15ea6 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_1553a - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_1553a - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_15eb6 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_15ed0 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_1553a - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_1553a - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_1553a - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_1553a - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_1553a - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_1553a - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_1553a - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_1553a - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_1553a - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_15eea - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_15f04 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_15f14 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_15f24 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_15f34 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_15f44 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_1553a - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_1553a - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_15f52 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_15f62 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_15f70 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_15f82 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_15f82 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_15f82 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_15f82 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_15f82 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_15f98 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_15fa8 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_15fb8 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_15fc8 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_15fd8 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_15fe8 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_15ff8 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_1553a - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_1553a - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_1553a - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_1553a - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_1553a - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_1553a - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_1553a - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_16008 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_16008 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_16008 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_16008 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_16008 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_16008 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_16008 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_16008 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_16008 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_16008 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_1553a - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_1553a - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_1553a - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_1553a - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_1553a - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_1553a - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_1553a - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_1553a - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_1553a - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_1553a - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_1553a - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_1553a - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_1553a - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_1553a - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_1553a - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_1601e - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_16030 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_16044 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_16058 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_16058 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_16058 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_16058 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_16058 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_16058 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_16058 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_16058 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_16058 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_16058 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_16058 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_16058 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_16058 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_16058 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_16058 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_16058 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_16058 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_16058 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_1553a - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_16070 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_1608a - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_160a4 - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_160be - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_160da - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_160ea - tsl9_service_table_1a378\n"
    ".word .Lservice63_15378_160fa - tsl9_service_table_1a378\n"
    ".size tsl9_service_table_1a378,1012\n"
    ".popsection\n"
);

/* Original15378..1611E:3494B/1419ops; JR153FC uses the relative table. */
TSL9_NATIVE __attribute__((section(".text.tsl9_runtime_unported_15378"))) void tsl9_runtime_unported_15378(void)
{
    __asm__ volatile (
        ".option push\n"
        ".option norelax\n"
        ".Lservice63_15378_153fe:\n"
        ".Lservice63_15378_15414:\n"
        ".Lservice63_15378_1542a:\n"
        ".Lservice63_15378_15442:\n"
        ".Lservice63_15378_1545a:\n"
        ".Lservice63_15378_15470:\n"
        ".Lservice63_15378_15486:\n"
        ".Lservice63_15378_1549e:\n"
        ".Lservice63_15378_154b4:\n"
        ".Lservice63_15378_154c2:\n"
        ".Lservice63_15378_154d2:\n"
        ".Lservice63_15378_154e2:\n"
        ".Lservice63_15378_154f2:\n"
        ".Lservice63_15378_15502:\n"
        ".Lservice63_15378_15518:\n"
        ".Lservice63_15378_1553a:\n"
        ".Lservice63_15378_15546:\n"
        ".Lservice63_15378_15558:\n"
        ".Lservice63_15378_15586:\n"
        ".Lservice63_15378_155a0:\n"
        ".Lservice63_15378_155b0:\n"
        ".Lservice63_15378_155c0:\n"
        ".Lservice63_15378_155ce:\n"
        ".Lservice63_15378_155e8:\n"
        ".Lservice63_15378_155f6:\n"
        ".Lservice63_15378_15606:\n"
        ".Lservice63_15378_15616:\n"
        ".Lservice63_15378_15626:\n"
        ".Lservice63_15378_15640:\n"
        ".Lservice63_15378_1565a:\n"
        ".Lservice63_15378_1566a:\n"
        ".Lservice63_15378_1567a:\n"
        ".Lservice63_15378_15694:\n"
        ".Lservice63_15378_156a4:\n"
        ".Lservice63_15378_156b4:\n"
        ".Lservice63_15378_156c2:\n"
        ".Lservice63_15378_156d0:\n"
        ".Lservice63_15378_156de:\n"
        ".Lservice63_15378_156f8:\n"
        ".Lservice63_15378_15712:\n"
        ".Lservice63_15378_15722:\n"
        ".Lservice63_15378_15732:\n"
        ".Lservice63_15378_15744:\n"
        ".Lservice63_15378_15756:\n"
        ".Lservice63_15378_15768:\n"
        ".Lservice63_15378_1577a:\n"
        ".Lservice63_15378_1578c:\n"
        ".Lservice63_15378_1579e:\n"
        ".Lservice63_15378_157b0:\n"
        ".Lservice63_15378_157c2:\n"
        ".Lservice63_15378_157d4:\n"
        ".Lservice63_15378_157e6:\n"
        ".Lservice63_15378_15802:\n"
        ".Lservice63_15378_15814:\n"
        ".Lservice63_15378_15826:\n"
        ".Lservice63_15378_1583e:\n"
        ".Lservice63_15378_1584e:\n"
        ".Lservice63_15378_1585e:\n"
        ".Lservice63_15378_158a0:\n"
        ".Lservice63_15378_158c6:\n"
        ".Lservice63_15378_158de:\n"
        ".Lservice63_15378_158f8:\n"
        ".Lservice63_15378_15912:\n"
        ".Lservice63_15378_15922:\n"
        ".Lservice63_15378_15932:\n"
        ".Lservice63_15378_1594c:\n"
        ".Lservice63_15378_1595c:\n"
        ".Lservice63_15378_1596c:\n"
        ".Lservice63_15378_15980:\n"
        ".Lservice63_15378_15994:\n"
        ".Lservice63_15378_159a4:\n"
        ".Lservice63_15378_159b4:\n"
        ".Lservice63_15378_159c8:\n"
        ".Lservice63_15378_159dc:\n"
        ".Lservice63_15378_159ec:\n"
        ".Lservice63_15378_15a06:\n"
        ".Lservice63_15378_15a20:\n"
        ".Lservice63_15378_15a3c:\n"
        ".Lservice63_15378_15a58:\n"
        ".Lservice63_15378_15a74:\n"
        ".Lservice63_15378_15a90:\n"
        ".Lservice63_15378_15aac:\n"
        ".Lservice63_15378_15ac8:\n"
        ".Lservice63_15378_15ada:\n"
        ".Lservice63_15378_15aec:\n"
        ".Lservice63_15378_15afa:\n"
        ".Lservice63_15378_15b0a:\n"
        ".Lservice63_15378_15b1a:\n"
        ".Lservice63_15378_15b2a:\n"
        ".Lservice63_15378_15b48:\n"
        ".Lservice63_15378_15b58:\n"
        ".Lservice63_15378_15b68:\n"
        ".Lservice63_15378_15b7a:\n"
        ".Lservice63_15378_15b8c:\n"
        ".Lservice63_15378_15b9e:\n"
        ".Lservice63_15378_15bb0:\n"
        ".Lservice63_15378_15bc2:\n"
        ".Lservice63_15378_15bdc:\n"
        ".Lservice63_15378_15bec:\n"
        ".Lservice63_15378_15bfc:\n"
        ".Lservice63_15378_15c16:\n"
        ".Lservice63_15378_15c26:\n"
        ".Lservice63_15378_15c36:\n"
        ".Lservice63_15378_15c46:\n"
        ".Lservice63_15378_15c56:\n"
        ".Lservice63_15378_15c64:\n"
        ".Lservice63_15378_15c74:\n"
        ".Lservice63_15378_15c84:\n"
        ".Lservice63_15378_15c94:\n"
        ".Lservice63_15378_15ca4:\n"
        ".Lservice63_15378_15cb4:\n"
        ".Lservice63_15378_15cc4:\n"
        ".Lservice63_15378_15cd4:\n"
        ".Lservice63_15378_15ce4:\n"
        ".Lservice63_15378_15cf4:\n"
        ".Lservice63_15378_15d04:\n"
        ".Lservice63_15378_15d14:\n"
        ".Lservice63_15378_15d24:\n"
        ".Lservice63_15378_15d34:\n"
        ".Lservice63_15378_15d44:\n"
        ".Lservice63_15378_15d5e:\n"
        ".Lservice63_15378_15d6e:\n"
        ".Lservice63_15378_15d7e:\n"
        ".Lservice63_15378_15d8c:\n"
        ".Lservice63_15378_15d9c:\n"
        ".Lservice63_15378_15dac:\n"
        ".Lservice63_15378_15dbc:\n"
        ".Lservice63_15378_15dcc:\n"
        ".Lservice63_15378_15ddc:\n"
        ".Lservice63_15378_15dfc:\n"
        ".Lservice63_15378_15e0c:\n"
        ".Lservice63_15378_15e1c:\n"
        ".Lservice63_15378_15e2c:\n"
        ".Lservice63_15378_15e3c:\n"
        ".Lservice63_15378_15e56:\n"
        ".Lservice63_15378_15e66:\n"
        ".Lservice63_15378_15e76:\n"
        ".Lservice63_15378_15e86:\n"
        ".Lservice63_15378_15e96:\n"
        ".Lservice63_15378_15ea6:\n"
        ".Lservice63_15378_15eb6:\n"
        ".Lservice63_15378_15ed0:\n"
        ".Lservice63_15378_15eea:\n"
        ".Lservice63_15378_15f04:\n"
        ".Lservice63_15378_15f14:\n"
        ".Lservice63_15378_15f24:\n"
        ".Lservice63_15378_15f34:\n"
        ".Lservice63_15378_15f44:\n"
        ".Lservice63_15378_15f52:\n"
        ".Lservice63_15378_15f62:\n"
        ".Lservice63_15378_15f70:\n"
        ".Lservice63_15378_15f82:\n"
        ".Lservice63_15378_15f98:\n"
        ".Lservice63_15378_15fa8:\n"
        ".Lservice63_15378_15fb8:\n"
        ".Lservice63_15378_15fc8:\n"
        ".Lservice63_15378_15fd8:\n"
        ".Lservice63_15378_15fe8:\n"
        ".Lservice63_15378_15ff8:\n"
        ".Lservice63_15378_16008:\n"
        ".Lservice63_15378_1601e:\n"
        ".Lservice63_15378_16030:\n"
        ".Lservice63_15378_16044:\n"
        ".Lservice63_15378_16058:\n"
        ".Lservice63_15378_16070:\n"
        ".Lservice63_15378_1608a:\n"
        ".Lservice63_15378_160a4:\n"
        ".Lservice63_15378_160be:\n"
        ".Lservice63_15378_160da:\n"
        ".Lservice63_15378_160ea:\n"
        ".Lservice63_15378_160fa:\n"
        ".option rvc\n"
        "ret\n"
        ".option pop\n"
    );
}
