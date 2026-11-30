/* Readable C for original v4.1.60 functions 0xF82C / 0xF838 / 0xF84A (image base 0x8000).
 * Helpers for the 0x2000BF90.. field state block (24 bytes, polled by 0xE0BA). Offline structural.
 *
 *   0xF82C(): [0x2000BF9A] = 1;
 *   0xF838(): [0x2000BF94] = [0x2000BF93];           // snapshot current -> previous
 *   0xF84A(): tail provider+72(0x2000BF90, 0, 24);   // zero the 24-byte block
 */
#include <stdint.h>

extern uint8_t g_bf9a, g_bf93, g_bf94;

typedef struct {
    void (*fill_72)(void *dst, uint32_t val, uint32_t len);   /* provider +72 */
} env_t;

void set_bf9a_f82c(void) { g_bf9a = 1; }

void snapshot_f838(void) { g_bf94 = g_bf93; }

void zero_block_f84a(const env_t *e) {
    e->fill_72((void *)0x2000BF90u, 0, 24);   /* tail */
}
