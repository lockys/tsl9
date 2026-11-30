/* Readable C for original v4.1.60 0x16DD4..0x16DFA (image base 0x8000): builds an 8-byte command buffer whose first
 * word is a constant selected by `which` (1 -> 0x14500399, 2 -> 0x39B00370, otherwise 0) with a zero second word, and
 * submits it via 0x16CC4(which, buf, 8, 1). Offline structural description only. */
#include <stdint.h>

typedef struct {
    void (*submit_16cc4)(uint32_t which, const void *buf, uint32_t len, uint32_t a3);  /* 0x16CC4 */
} cc_env_t;

void commit_cmd_16dd4(const cc_env_t *e, uint32_t which) {
    uint32_t buf[2] = { 0, 0 };
    if (which == 1)
        buf[0] = 0x14500399u;
    else if (which == 2)
        buf[0] = 0x39B00370u;
    e->submit_16cc4(which, buf, 8, 1);
}
