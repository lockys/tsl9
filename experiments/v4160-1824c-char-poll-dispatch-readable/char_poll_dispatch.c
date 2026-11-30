/* Readable C for original v4.1.60 0x18232/0x1824C.. (image base 0x8000): per-characteristic sensor poll dispatcher.
 * Given a characteristic index (0..9), it copies that characteristic's 8-byte descriptor slot from the table at
 * *(gp+84), checks a validity marker, reads the matching sensor frame, compares four extracted fields against stored
 * thresholds (storing per-field change flags), and finally either schedules a notify+recheck (if a change is pending)
 * or acknowledges. Entry 0x18232 sets up the copy; 0x1824C is the prologue. Offline structural description only.
 *
 * The entry/dispatch/copy/frame-select slice is differentially verified; the threshold-comparison and change-detect
 * schedule tail (which spans ~16 PC-relative global flag/threshold bytes) is transcribed structurally from the
 * disassembly and is NOT differentially tested here. */
#include <stdint.h>
#include <stddef.h>

typedef struct {
    void *(*copy)(void *dst, const void *src, uint32_t n);          /* provider +76 */
    void (*read_frame_82a8)(uint32_t a0, uint32_t cmd, void *dst);  /* 0x82A8 */
    void (*mark_9454)(uint32_t a0);                                 /* 0x9454 */
    void (*schedule_9124)(void *cb, uint32_t a1, uint32_t ticks, uint32_t a3); /* 0x9124 */
    void (*ack_9508)(uint32_t a0);                                  /* 0x9508 */
    const uint8_t *const *gp84;    /* descriptor table base: *gp84 */
    uint8_t *dest;                 /* copied-descriptor scratch (branch-specific) */
    void *recheck_cb;              /* scheduled callback */
    const uint8_t *pending1;       /* [0x2000C932] */
    const uint8_t *pending2;       /* [0x2000C944] */
} cpd_env_t;

/* threshold-comparison tail (structural; see README): extract 4 fields from the frame and slt/sltu each against a
 * stored threshold, writing the boolean result to a per-field global flag. */
static void compare_fields(const cpd_env_t *e, const uint8_t *frame);  /* defined structurally elsewhere */

void char_poll_dispatch_18232(const cpd_env_t *e, uint32_t idx) {
    if (idx > 9)
        return;

    /* copy this characteristic's 8-byte descriptor slot out of the table */
    const uint8_t *slot = *e->gp84 + (idx + 2) * 8;
    e->copy(e->dest, slot, 8);

    if (e->dest[6] == 0x5A) {           /* valid descriptor */
        uint8_t frame[16];
        e->read_frame_82a8(1, (idx <= 4) ? 16 : 17, frame);
        compare_fields(e, frame);       /* 4 threshold comparisons -> change flags (structural) */
    }

    /* change-detect tail: if a change is pending, notify and reschedule; else acknowledge. */
    if (*e->pending1 || *e->pending2) {
        e->mark_9454(1);
        e->schedule_9124(e->recheck_cb, 1, 50, 0);
    } else {
        e->ack_9508(0);
    }
}

static void compare_fields(const cpd_env_t *e, const uint8_t *frame) {
    /* Structural: the firmware extracts f0=((w1&0x7F)<<5)|(w0>>27), f1=(w1>>8)&0xFFF, f2=w1>>20, f3=w2&0xFFF
     * (same packing as 0x17CF4) and does sltu/slt(field, threshold) storing each boolean to a per-field global. */
    (void)e; (void)frame;
}
