/* Readable C for original v4.1.60 0x12A08..0x12A6C (image base 0x8000): the frame_send routine used throughout the
 * image. Two gates (0x81AA "link up?" and 0x821E "ready?") decide whether to emit; frames with byte 11 set take an
 * alternate path (0x16B7C). Otherwise a small header + payload buffer is built and handed to the output sink at
 * 0x18CA4 (hardware/queue address 0x40006400). Offline structural description only. */
#include <stdint.h>

typedef struct {
    uint32_t (*gate_81aa)(void);                         /* 0x81AA */
    uint32_t (*gate_821e)(uint32_t a0);                  /* 0x821E */
    void     (*alt_16b7c)(uint8_t *frame);               /* 0x16B7C */
    void     (*copy)(void *dst, const void *src, uint32_t n);   /* +76 */
    void     (*sink_18ca4)(uint32_t dst, const void *buf);      /* 0x18CA4 */
} fs_env_t;

#define SINK_ADDR 0x40006400u

typedef struct {
    uint32_t type;      /* +0  frame[0..1] (zero-extended) */
    uint8_t  z0, z1;    /* +4..5  (buf+8..9 in the stack frame) = 0 */
    uint8_t  len;       /* +6  frame[2] */
    uint8_t  payload[]; /* +7  frame[2] bytes copied from frame+3 */
} fs_buf_t;

void frame_send(const fs_env_t *e, uint8_t *frame) {
    uint16_t type = (uint16_t)(frame[0] | (frame[1] << 8));

    if (e->gate_81aa() == 0 && type != 1) return;        /* gate 1: link must be up (or a type-1 frame) */
    if (e->gate_821e(0) == 0) return;                    /* gate 2: output must be ready */

    if (frame[11] != 0) { e->alt_16b7c(frame); return; } /* alternate send path */

    {
        uint8_t buf[32];
        fs_buf_t *b = (fs_buf_t *)buf;
        b->type = type;
        b->z0 = 0;
        b->z1 = 0;
        b->len = frame[2];
        e->copy(b->payload, frame + 3, frame[2]);
        e->sink_18ca4(SINK_ADDR, buf);
    }
}
