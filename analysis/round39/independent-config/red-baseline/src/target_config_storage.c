#include "target_config_storage.h"
#if !defined(__riscv) || __riscv_xlen != 32
#error "Original RV32 register/ROM/GP/Flash mapping required; do not run on host"
#endif
#define TSL9_NATIVE __attribute__((naked, noinline, used))
/* Readable instruction reconstruction, no original firmware blob or dummy target.
 * Flash helpers retain fresh status polls with no invented timeout/error behavior.
 * ROM4004C copy units and mapping 08077B00 are unverified; do not execute/flash.
 * 935C and its identity-related downstream chain are intentionally opaque. */
#ifdef __cplusplus
extern "C" {
#endif
extern unsigned char __tsl9_config_records[];
extern void tsl9_runtime_unported_935c(void);
#ifdef __cplusplus
}
#endif
static void tsl9_config_persist_9d76(void) __asm__("tsl9_config_persist_9d76") TSL9_NATIVE;
static void tsl9_config_read_9d9e(void) __asm__("tsl9_config_read_9d9e") TSL9_NATIVE;
static void tsl9_storage_page_9b6c(void) __asm__("tsl9_storage_page_9b6c") TSL9_NATIVE;
static void tsl9_storage_status_18be4(void) __asm__("tsl9_storage_status_18be4") TSL9_NATIVE;
static void tsl9_storage_unlock_18bec(void) __asm__("tsl9_storage_unlock_18bec") TSL9_NATIVE;
static void tsl9_storage_lock_18c0a(void) __asm__("tsl9_storage_lock_18c0a") TSL9_NATIVE;
static void tsl9_storage_erase_18c18(void) __asm__("tsl9_storage_erase_18c18") TSL9_NATIVE;
static void tsl9_storage_program_18c46(void) __asm__("tsl9_storage_program_18c46") TSL9_NATIVE;

TSL9_NATIVE __attribute__((section(".text.tsl9_runtime_unported_9e2c"))) void tsl9_config_init(void)
{ __asm__ volatile (".option push\n.option rvc\nret\n.option pop\n"); }

TSL9_NATIVE __attribute__((section(".text.tsl9_runtime_unported_14a54"))) void tsl9_records_init(void)
{ __asm__ volatile (".option push\n.option rvc\nret\n.option pop\n"); }

static TSL9_NATIVE __attribute__((section(".text.tsl9_config_persist_9d76"))) void tsl9_config_persist_9d76(void)
{ __asm__ volatile (".option push\n.option rvc\nret\n.option pop\n"); }

static TSL9_NATIVE __attribute__((section(".text.tsl9_config_read_9d9e"))) void tsl9_config_read_9d9e(void)
{ __asm__ volatile (".option push\n.option rvc\nret\n.option pop\n"); }

static TSL9_NATIVE __attribute__((section(".text.tsl9_storage_page_9b6c"))) void tsl9_storage_page_9b6c(void)
{ __asm__ volatile (".option push\n.option rvc\nret\n.option pop\n"); }

static TSL9_NATIVE __attribute__((section(".text.tsl9_storage_status_18be4"))) void tsl9_storage_status_18be4(void)
{ __asm__ volatile (".option push\n.option rvc\nret\n.option pop\n"); }

static TSL9_NATIVE __attribute__((section(".text.tsl9_storage_unlock_18bec"))) void tsl9_storage_unlock_18bec(void)
{ __asm__ volatile (".option push\n.option rvc\nret\n.option pop\n"); }

static TSL9_NATIVE __attribute__((section(".text.tsl9_storage_lock_18c0a"))) void tsl9_storage_lock_18c0a(void)
{ __asm__ volatile (".option push\n.option rvc\nret\n.option pop\n"); }

static TSL9_NATIVE __attribute__((section(".text.tsl9_storage_erase_18c18"))) void tsl9_storage_erase_18c18(void)
{ __asm__ volatile (".option push\n.option rvc\nret\n.option pop\n"); }

static TSL9_NATIVE __attribute__((section(".text.tsl9_storage_program_18c46"))) void tsl9_storage_program_18c46(void)
{ __asm__ volatile (".option push\n.option rvc\nret\n.option pop\n"); }
