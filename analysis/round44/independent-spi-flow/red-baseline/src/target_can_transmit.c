#include "target_can_transmit.h"
#if !defined(__riscv) || __riscv_xlen != 32
#error "Original RV32 GP, CAN/SPI, ROM and SRAM contracts required"
#endif
#define TSL9_NATIVE __attribute__((naked, noinline, used))
/* Offline static reconstruction. No original/rebuilt target execution or hardware operation.
 * Preserve raw DLC, fresh reads, partial stack writes and original unbounded clock waits.
 * 8518 is fresh-resynchronized; two local AUIPC0 computed-store sites remain exact.
 * Status output C28C is an explicit layout UND, not a guessed new allocation. */
#ifdef __cplusplus
extern "C" {
#endif
extern unsigned char __tsl9_can_status_record[];
extern void tsl9_shared_clock_register_entry(void) __asm__("tsl9_internal_periph_clock_81b0");
extern void tsl9_shared_enqueue_register_entry(void) __asm__("tsl9_internal_can_enqueue_129d8");
#ifdef __cplusplus
}
#endif
static void tsl9_tx_gate_8214(void) __asm__("tsl9_tx_gate_8214") TSL9_NATIVE;
static void tsl9_tx_memset_8518(void) __asm__("tsl9_tx_memset_8518") TSL9_NATIVE;
static void tsl9_tx_apply_c544(void) __asm__("tsl9_tx_apply_c544") TSL9_NATIVE;
static void tsl9_tx_clear_c634(void) __asm__("tsl9_tx_clear_c634") TSL9_NATIVE;
static void tsl9_spi_byte_1660a(void) __asm__("tsl9_spi_byte_1660a") TSL9_NATIVE;
static void tsl9_spi_write_16652(void) __asm__("tsl9_spi_write_16652") TSL9_NATIVE;
static void tsl9_spi_modify_166b2(void) __asm__("tsl9_spi_modify_166b2") TSL9_NATIVE;
static void tsl9_spi_read_16708(void) __asm__("tsl9_spi_read_16708") TSL9_NATIVE;
static void tsl9_spi_wait_16750(void) __asm__("tsl9_spi_wait_16750") TSL9_NATIVE;
static void tsl9_spi_write_reg_167a4(void) __asm__("tsl9_spi_write_reg_167a4") TSL9_NATIVE;
static void tsl9_spi_capture_167f0(void) __asm__("tsl9_spi_capture_167f0") TSL9_NATIVE;
static void tsl9_spi_transmit_168f0(void) __asm__("tsl9_spi_transmit_168f0") TSL9_NATIVE;
static void tsl9_can_mailbox_189f8(void) __asm__("tsl9_can_mailbox_189f8") TSL9_NATIVE;

/* RED scaffold for original 0x8202; no reconstructed production behavior. */
TSL9_NATIVE __attribute__((section(".text.tsl9_runtime_unported_8202"))) void tsl9_can_gate_reset(void)
{
    __asm__ volatile ("ret\n");
}

/* RED scaffold for original 0x8214; no reconstructed production behavior. */
static TSL9_NATIVE __attribute__((section(".text.tsl9_tx_gate_8214"))) void tsl9_tx_gate_8214(void)
{
    __asm__ volatile ("ret\n");
}

/* RED scaffold for original 0x8518; no reconstructed production behavior. */
static TSL9_NATIVE __attribute__((section(".text.tsl9_tx_memset_8518"))) void tsl9_tx_memset_8518(void)
{
    __asm__ volatile ("ret\n");
}

/* RED scaffold for original 0xc544; no reconstructed production behavior. */
static TSL9_NATIVE __attribute__((section(".text.tsl9_tx_apply_c544"))) void tsl9_tx_apply_c544(void)
{
    __asm__ volatile ("ret\n");
}

/* RED scaffold for original 0xc612; no reconstructed production behavior. */
TSL9_NATIVE __attribute__((section(".text.tsl9_runtime_unported_c612"))) void tsl9_rf_status_receive(void)
{
    __asm__ volatile ("ret\n");
}

/* RED scaffold for original 0xc634; no reconstructed production behavior. */
static TSL9_NATIVE __attribute__((section(".text.tsl9_tx_clear_c634"))) void tsl9_tx_clear_c634(void)
{
    __asm__ volatile ("ret\n");
}

/* RED scaffold for original 0x12864; no reconstructed production behavior. */
TSL9_NATIVE __attribute__((section(".text.tsl9_runtime_unported_12864"))) void tsl9_can_transmit(void)
{
    __asm__ volatile ("ret\n");
}

/* RED scaffold for original 0x1660a; no reconstructed production behavior. */
static TSL9_NATIVE __attribute__((section(".text.tsl9_spi_byte_1660a"))) void tsl9_spi_byte_1660a(void)
{
    __asm__ volatile ("ret\n");
}

/* RED scaffold for original 0x16652; no reconstructed production behavior. */
static TSL9_NATIVE __attribute__((section(".text.tsl9_spi_write_16652"))) void tsl9_spi_write_16652(void)
{
    __asm__ volatile ("ret\n");
}

/* RED scaffold for original 0x166b2; no reconstructed production behavior. */
static TSL9_NATIVE __attribute__((section(".text.tsl9_spi_modify_166b2"))) void tsl9_spi_modify_166b2(void)
{
    __asm__ volatile ("ret\n");
}

/* RED scaffold for original 0x16708; no reconstructed production behavior. */
static TSL9_NATIVE __attribute__((section(".text.tsl9_spi_read_16708"))) void tsl9_spi_read_16708(void)
{
    __asm__ volatile ("ret\n");
}

/* RED scaffold for original 0x16750; no reconstructed production behavior. */
static TSL9_NATIVE __attribute__((section(".text.tsl9_spi_wait_16750"))) void tsl9_spi_wait_16750(void)
{
    __asm__ volatile ("ret\n");
}

/* RED scaffold for original 0x167a4; no reconstructed production behavior. */
static TSL9_NATIVE __attribute__((section(".text.tsl9_spi_write_reg_167a4"))) void tsl9_spi_write_reg_167a4(void)
{
    __asm__ volatile ("ret\n");
}

/* RED scaffold for original 0x167f0; no reconstructed production behavior. */
static TSL9_NATIVE __attribute__((section(".text.tsl9_spi_capture_167f0"))) void tsl9_spi_capture_167f0(void)
{
    __asm__ volatile ("ret\n");
}

/* RED scaffold for original 0x1687e; no reconstructed production behavior. */
TSL9_NATIVE __attribute__((section(".text.tsl9_runtime_unported_1687e"))) void tsl9_spi_receive_task(void)
{
    __asm__ volatile ("ret\n");
}

/* RED scaffold for original 0x168f0; no reconstructed production behavior. */
static TSL9_NATIVE __attribute__((section(".text.tsl9_spi_transmit_168f0"))) void tsl9_spi_transmit_168f0(void)
{
    __asm__ volatile ("ret\n");
}

/* RED scaffold for original 0x189f8; no reconstructed production behavior. */
static TSL9_NATIVE __attribute__((section(".text.tsl9_can_mailbox_189f8"))) void tsl9_can_mailbox_189f8(void)
{
    __asm__ volatile ("ret\n");
}
