#include "target_can_filters.h"
#if !defined(__riscv) || __riscv_xlen != 32
#error "Original RV32 CAN filter, SPI and ROM register contracts required"
#endif
#define TSL9_NATIVE __attribute__((naked, noinline, used))
/* Fixed server V4.1.00 instruction reconstruction, not hardware/ROM or OTA proof.
 * Preserve raw channel, byte-wrapped gate, partial stack fields and fresh reads. */
#ifdef __cplusplus
extern "C" {
#endif
extern void tsl9_internal_spi_write_16652(void);
extern void tsl9_internal_spi_wait_16750(void);
extern void tsl9_internal_spi_write_reg_167a4(void);
#ifdef __cplusplus
}
#endif
static void tsl9_can_filter_fill_12780(void) __asm__("tsl9_can_filter_fill_12780") TSL9_NATIVE;
static void tsl9_spi_select_165cc(void) __asm__("tsl9_spi_select_165cc") TSL9_NATIVE;
static void tsl9_spi_filters_16a38(void) __asm__("tsl9_spi_filters_16a38") TSL9_NATIVE;
static void tsl9_can_filter_regs_188f6(void) __asm__("tsl9_can_filter_regs_188f6") TSL9_NATIVE;

/* RED missing original 0x12780..0x12820. */
static TSL9_NATIVE __attribute__((section(".text.tsl9_can_filter_fill_12780"))) void tsl9_can_filter_fill_12780(void) {
    __asm__ volatile(".option push\n.option rvc\nret\n.option pop\n");
}

/* RED missing original 0x1290a..0x1291c. */
TSL9_NATIVE __attribute__((section(".text.tsl9_runtime_unported_1290a"))) void tsl9_can_route_filters(void) {
    __asm__ volatile(".option push\n.option rvc\nret\n.option pop\n");
}

/* RED missing original 0x165cc..0x1660a. */
static TSL9_NATIVE __attribute__((section(".text.tsl9_spi_select_165cc"))) void tsl9_spi_select_165cc(void) {
    __asm__ volatile(".option push\n.option rvc\nret\n.option pop\n");
}

/* RED missing original 0x16a38..0x16b20. */
static TSL9_NATIVE __attribute__((section(".text.tsl9_spi_filters_16a38"))) void tsl9_spi_filters_16a38(void) {
    __asm__ volatile(".option push\n.option rvc\nret\n.option pop\n");
}

/* RED missing original 0x188f6..0x189f8. */
static TSL9_NATIVE __attribute__((section(".text.tsl9_can_filter_regs_188f6"))) void tsl9_can_filter_regs_188f6(void) {
    __asm__ volatile(".option push\n.option rvc\nret\n.option pop\n");
}
