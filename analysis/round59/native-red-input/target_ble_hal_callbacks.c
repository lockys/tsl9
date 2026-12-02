#include "target_ble_hal_callbacks.h"
#if !defined(__riscv) || __riscv_xlen != 32
#error "RV32 original-register entries; never execute on the host."
#endif
#define TSL9_NATIVE __attribute__((naked,noinline,used))
/* Fixed server V4.1.00 executable code only. Preserve original indirect ROM
 * access, Flash operation order, ignored statuses, fixed program helper,
 * polling without timeout, ADC register save/restore and original return values.
 * These entries are not a safe flashing API and do not prove physical ABI. */
#ifdef __cplusplus
extern "C" {
#endif
extern void tsl9_internal_memset_8518(void);
extern void tsl9_internal_flash_unlock_18bec(void);
extern void tsl9_internal_flash_lock_18c0a(void);
extern void tsl9_internal_flash_erase_18c18(void);
extern void tsl9_internal_flash_program_18c46(void);
extern void tsl9_internal_rcc_apb2_18e78(void);
extern void tsl9_internal_rcc_apb2_reset_18eb4(void);
#ifdef __cplusplus
}
#endif
static TSL9_NATIVE void tsl9_hal_adc_reset_18636(void) __asm__("tsl9_hal_adc_reset_18636");
static TSL9_NATIVE void tsl9_hal_adc_configure_18682(void) __asm__("tsl9_hal_adc_configure_18682");
static TSL9_NATIVE void tsl9_hal_adc_enable_186da(void) __asm__("tsl9_hal_adc_enable_186da");
static TSL9_NATIVE void tsl9_hal_adc_start_186ea(void) __asm__("tsl9_hal_adc_start_186ea");
static TSL9_NATIVE void tsl9_hal_adc_channel_18702(void) __asm__("tsl9_hal_adc_channel_18702");
static TSL9_NATIVE void tsl9_hal_adc_data_187ba(void) __asm__("tsl9_hal_adc_data_187ba");
static TSL9_NATIVE void tsl9_hal_adc_temperature_187c2(void) __asm__("tsl9_hal_adc_temperature_187c2");
static TSL9_NATIVE void tsl9_hal_adc_flag_187e2(void) __asm__("tsl9_hal_adc_flag_187e2");
static TSL9_NATIVE void tsl9_hal_adc_buffer_187ec(void) __asm__("tsl9_hal_adc_buffer_187ec");
static TSL9_NATIVE void tsl9_hal_adc_clock_18de0(void) __asm__("tsl9_hal_adc_clock_18de0");
static TSL9_NATIVE void tsl9_hal_delay_ticks_194b8(void) __asm__("tsl9_hal_delay_ticks_194b8");

/* Original0x194ee..0x1950c: 13 instructions/30 bytes. */
TSL9_NATIVE __attribute__((section(".text.tsl9_runtime_unported_194ee"))) void tsl9_runtime_unported_194ee(void)
{
    __asm__ volatile ("ret");
}

/* Original0x19512..0x19544: 20 instructions/50 bytes. */
TSL9_NATIVE __attribute__((section(".text.tsl9_runtime_unported_19512"))) void tsl9_runtime_unported_19512(void)
{
    __asm__ volatile ("ret");
}

/* Original0x19544..0x196b0: 130 instructions/364 bytes. */
TSL9_NATIVE __attribute__((section(".text.tsl9_runtime_unported_19544"))) void tsl9_runtime_unported_19544(void)
{
    __asm__ volatile ("ret");
}

/* Original0x194b8..0x194ee: 22 instructions/54 bytes. */
static TSL9_NATIVE __attribute__((section(".text.tsl9_hal_delay_ticks_194b8"))) void tsl9_hal_delay_ticks_194b8(void)
{
    __asm__ volatile ("ret");
}

/* Original0x18636..0x18682: 25 instructions/76 bytes. */
static TSL9_NATIVE __attribute__((section(".text.tsl9_hal_adc_reset_18636"))) void tsl9_hal_adc_reset_18636(void)
{
    __asm__ volatile ("ret");
}

/* Original0x18682..0x186da: 37 instructions/88 bytes. */
static TSL9_NATIVE __attribute__((section(".text.tsl9_hal_adc_configure_18682"))) void tsl9_hal_adc_configure_18682(void)
{
    __asm__ volatile ("ret");
}

/* Original0x186da..0x186ea: 7 instructions/16 bytes. */
static TSL9_NATIVE __attribute__((section(".text.tsl9_hal_adc_enable_186da"))) void tsl9_hal_adc_enable_186da(void)
{
    __asm__ volatile ("ret");
}

/* Original0x186ea..0x18702: 10 instructions/24 bytes. */
static TSL9_NATIVE __attribute__((section(".text.tsl9_hal_adc_start_186ea"))) void tsl9_hal_adc_start_186ea(void)
{
    __asm__ volatile ("ret");
}

/* Original0x18702..0x187ba: 64 instructions/184 bytes. */
static TSL9_NATIVE __attribute__((section(".text.tsl9_hal_adc_channel_18702"))) void tsl9_hal_adc_channel_18702(void)
{
    __asm__ volatile ("ret");
}

/* Original0x187ba..0x187c2: 4 instructions/8 bytes. */
static TSL9_NATIVE __attribute__((section(".text.tsl9_hal_adc_data_187ba"))) void tsl9_hal_adc_data_187ba(void)
{
    __asm__ volatile ("ret");
}

/* Original0x187c2..0x187e2: 12 instructions/32 bytes. */
static TSL9_NATIVE __attribute__((section(".text.tsl9_hal_adc_temperature_187c2"))) void tsl9_hal_adc_temperature_187c2(void)
{
    __asm__ volatile ("ret");
}

/* Original0x187e2..0x187ec: 4 instructions/10 bytes. */
static TSL9_NATIVE __attribute__((section(".text.tsl9_hal_adc_flag_187e2"))) void tsl9_hal_adc_flag_187e2(void)
{
    __asm__ volatile ("ret");
}

/* Original0x187ec..0x18804: 10 instructions/24 bytes. */
static TSL9_NATIVE __attribute__((section(".text.tsl9_hal_adc_buffer_187ec"))) void tsl9_hal_adc_buffer_187ec(void)
{
    __asm__ volatile ("ret");
}

/* Original0x18de0..0x18df2: 8 instructions/18 bytes. */
static TSL9_NATIVE __attribute__((section(".text.tsl9_hal_adc_clock_18de0"))) void tsl9_hal_adc_clock_18de0(void)
{
    __asm__ volatile ("ret");
}
