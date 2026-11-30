/* Readable C for original v4.1.60 0xB1B6..0xB21E (image base 0x8000): a frame processor gated on config byte gp[198].
 * If the byte's high bit (bit 7) is clear, it does nothing. Otherwise it clears bit 7 and uses the low 7 bits v to
 * edit frame[3]:
 *   v <= 1 : frame[3] = (frame[3] & 0xE3) | ((v & 7) << 2);
 *   v == 2 : frame[3] = (frame[3] & 0xE3) | 0x18;
 *   v  > 2 : frame[3] unchanged.
 * Then it bumps frame[9] by 16, sets frame[10] = 0xED00(frame, 7) & 0xFF, and sends the frame via frame_send (0x12A08).
 * Offline structural description only. */
#include <stdint.h>

typedef struct {
    uint32_t (*ed00)(void *frame, uint32_t a1);  /* 0xED00 */
    void (*frame_send)(void *frame);              /* 0x12A08 (tail) */
} fp_env_t;

/* cfg points at gp[198] */
void frame_proc_b1b6(const fp_env_t *e, uint8_t *frame, uint8_t *cfg) {
    if ((*cfg & 0x80) == 0)
        return;                        /* bit 7 clear: nothing to do */

    uint8_t v = (uint8_t)(*cfg & 0x7f);
    *cfg = v;                          /* clear bit 7 */

    if (v <= 1)
        frame[3] = (uint8_t)((frame[3] & 0xE3) | ((v & 7) << 2));
    else if (v == 2)
        frame[3] = (uint8_t)((frame[3] & 0xE3) | 0x18);
    /* v > 2: frame[3] unchanged */

    frame[9] = (uint8_t)(frame[9] + 16);
    frame[10] = (uint8_t)e->ed00(frame, 7);
    e->frame_send(frame);
}
