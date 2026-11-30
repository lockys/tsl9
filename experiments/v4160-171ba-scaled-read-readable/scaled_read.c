/* Readable C for original v4.1.60 0x171BA..0x171DC (image base 0x8000): reads a raw sensor value via provider slot +96
 * (with arguments gp[365] and 1), scales it by 10/16 and adds 50, returning the converted value (used as the 16-bit
 * field in the status record). Offline structural description only. */
#include <stdint.h>

typedef struct {
    uint32_t (*read_96)(uint32_t channel, uint32_t a1);  /* provider +96 */
} sr_env_t;

uint32_t scaled_read_171ba(const sr_env_t *e, uint8_t gp365) {
    uint32_t raw = e->read_96(gp365, 1);
    return ((raw * 10u) >> 4) + 50u;
}
