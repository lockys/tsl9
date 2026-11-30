/* Readable C for original v4.1.60 0x12D0E..0x12D4A (image base 0x8000): the RX-consumer handler for a type-1
 * "04 B5 62 00" record. It acknowledges (0x820C), applies byte 6 (0x9454), schedules (0x9B36), then issues two
 * output_select (0x12ABE) calls driven by byte 11. Offline structural description only. */
#include <stdint.h>

typedef struct {
    void (*ack_820c)(void);                                      /* 0x820C */
    void (*apply_9454)(uint8_t v);                               /* 0x9454 */
    void (*sched_9b36)(uint32_t a0);                             /* 0x9B36 */
    void (*output_select)(uint32_t a0, const void *buf, uint32_t len);  /* 0x12ABE */
} cb_env_t;

/* `buf` is the dequeued 12-byte record. */
void cmd_byte5_0(const cb_env_t *e, const uint8_t *buf) {
    e->ack_820c();
    e->apply_9454(buf[6]);
    e->sched_9b36(0);

    {
        uint8_t arg0[2] = {0, 0};
        e->output_select(buf[11], arg0, 2);
    }
    {
        uint8_t arg1[2] = {1, 0};
        e->output_select(buf[11] == 2 ? 1u : 2u, arg1, 2);
    }
}
