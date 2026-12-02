#include "target_bus_init.h"
#if !defined(__riscv) || __riscv_xlen != 32
#error "Original RV32 GP, ROM, CAN/SPI and SRAM contracts required"
#endif
#define TSL9_NATIVE __attribute__((naked, noinline, used))
/* Offline static reconstruction only.
 * Preserve raw fields, exact halfword/word accesses, fresh reads and poll budgets.
 * Original callback address and SRAM blocks remain explicit UND references.
 * Shared GPIO/memset aliases reference the existing complete bodies. */
#ifdef __cplusplus
extern "C" {
#endif
extern unsigned char __tsl9_can_rx_slots[];
extern unsigned char __tsl9_can_aux_state[];
extern void tsl9_shared_gpio_setup_entry(void) __asm__("tsl9_internal_gpio_setup_9a02");
extern void tsl9_shared_memset_entry(void) __asm__("tsl9_internal_memset_8518");
extern void tsl9_runtime_unported_16c6c(void);
#ifdef __cplusplus
}
#endif
static void tsl9_init_can_registers_18804(void) __asm__("tsl9_init_can_registers_18804") TSL9_NATIVE;
static void tsl9_init_exti_config_18b70(void) __asm__("tsl9_init_exti_config_18b70") TSL9_NATIVE;
static void tsl9_init_gpio_route_18d9e(void) __asm__("tsl9_init_gpio_route_18d9e") TSL9_NATIVE;
static void tsl9_init_spi_registers_19418(void) __asm__("tsl9_init_spi_registers_19418") TSL9_NATIVE;
static void tsl9_init_spi_enable_19472(void) __asm__("tsl9_init_spi_enable_19472") TSL9_NATIVE;

TSL9_NATIVE __attribute__((section(".text.tsl9_runtime_unported_12b9c"))) void tsl9_can_initialize(void)
{
    __asm__ volatile ("ret");
}

TSL9_NATIVE __attribute__((section(".text.tsl9_runtime_unported_16dac"))) void tsl9_spi_peripheral_initialize(void)
{
    __asm__ volatile ("ret");
}

static TSL9_NATIVE __attribute__((section(".text.tsl9_init_can_registers_18804"))) void tsl9_init_can_registers_18804(void)
{
    __asm__ volatile ("ret");
}

static TSL9_NATIVE __attribute__((section(".text.tsl9_init_exti_config_18b70"))) void tsl9_init_exti_config_18b70(void)
{
    __asm__ volatile ("ret");
}

static TSL9_NATIVE __attribute__((section(".text.tsl9_init_gpio_route_18d9e"))) void tsl9_init_gpio_route_18d9e(void)
{
    __asm__ volatile ("ret");
}

static TSL9_NATIVE __attribute__((section(".text.tsl9_init_spi_registers_19418"))) void tsl9_init_spi_registers_19418(void)
{
    __asm__ volatile ("ret");
}

static TSL9_NATIVE __attribute__((section(".text.tsl9_init_spi_enable_19472"))) void tsl9_init_spi_enable_19472(void)
{
    __asm__ volatile ("ret");
}
