/* Readable C for original v4.1.60 0x12D78..0x12D90 (image base 0x8000): the RX-consumer handler for records whose type
 * is not 1. It is gated by cfg[4] bit 3 and the link check 0x81AA, then forwards the record to 0x14D2E. After it the
 * consumer loop continues. Offline structural description only. */
#include <stdint.h>

typedef struct {
    uint32_t (*gate_81aa)(void);                 /* 0x81AA */
    void     (*forward_14d2e)(const uint8_t *buf);  /* 0x14D2E */
} co_env_t;

/* `cfg` = *(GP+84); `buf` is the dequeued 12-byte record. */
void cmd_other(const co_env_t *e, const uint8_t *cfg, const uint8_t *buf) {
    if (cfg[4] & 8) return;             /* this type is disabled */
    if (e->gate_81aa() == 0) return;    /* link not up */
    e->forward_14d2e(buf);
}
