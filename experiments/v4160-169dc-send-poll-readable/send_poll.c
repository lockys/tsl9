/* Readable C for original v4.1.60 0x169DC..0x16A2E (image base 0x8000): sends a command via io_cmd5 (0x1693E) with
 * (which, 15, 224, want), then polls the device status (read via 0x16994(which, 14), masked with 224) until it equals
 * `want`, giving up after about 5 ticks (0x81B0). Returns 0 when matched, 1 on timeout. Offline structural description
 * only. */
#include <stdint.h>

typedef struct {
    void (*io_cmd5)(uint32_t which, uint32_t p1, uint32_t p2, uint32_t p3);  /* 0x1693E */
    uint32_t (*ticks)(void);                                                 /* 0x81B0 */
    uint32_t (*read_16994)(uint32_t which, uint32_t a1);                     /* 0x16994 */
} sp_env_t;

uint32_t send_poll_169dc(const sp_env_t *e, uint32_t which, uint32_t want) {
    e->io_cmd5(which, 15, 224, want);

    uint32_t t0 = e->ticks();
    for (;;) {
        uint32_t t = e->ticks();
        if ((uint32_t)(t - t0) > 5)
            return 1;                      /* timeout */
        if ((e->read_16994(which, 14) & 224) == want)
            return 0;                      /* matched */
    }
}
