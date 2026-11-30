/* Readable C for original v4.1.60 0x17CF4..0x17F7A (image base 0x8000): decode two 16-byte sensor frames and debounce
 * four fields of each against stored thresholds, accumulating a change-detect status word, then send it and re-arm.
 * Each frame is fetched with 0x82A8(1, cmd, &frame); its words are w0 = frame[0:4], w1 = frame[4:8], w2 = frame[8:12].
 * The four fields of a frame are packed as:
 *   f0 = ((w1 & 0x7F) << 5) | (w0 >> 27);   // 12-bit
 *   f1 = (w1 >> 8) & 0xFFF;                  // 12-bit
 *   f2 = w1 >> 20;                           // 12-bit
 *   f3 = w2 & 0xFFF;                         // 12-bit
 * Each field is run through the hysteresis comparator 0x17CB2 against a per-field threshold/flag, with a per-field
 * (mask_hi, mask_lo) pair OR-ed into the shared status word on a crossing. Frame 1 (cmd 16) and frame 2 (cmd 17) are
 * each gated by a flag byte ([0x2000C932], [0x2000C944]). Finally the status word is published, 0x17C4E() sends it,
 * and (if two guard flags are clear) 0x90B0(&0x17CF4) re-arms this decoder. Offline structural description only. */
#include <stdint.h>

#define GATE1 ((volatile uint8_t *)0x2000C932u)
#define GATE2 ((volatile uint8_t *)0x2000C944u)

typedef struct { uint8_t *flag; uint8_t mode; uint16_t thr; uint32_t mask_hi, mask_lo; } field_cfg_t;

typedef struct {
    void (*read_frame_82a8)(uint32_t a0, uint32_t cmd, void *dst);   /* 0x82A8 */
    void (*compare_17cb2)(uint8_t *flag, uint32_t mode, uint32_t *word,
                          uint32_t mask_hi, uint32_t mask_lo, uint32_t value, uint32_t thr);  /* 0x17CB2 */
    void (*send_17c4e)(void);                                        /* 0x17C4E */
    void (*arm_90b0)(void *cb);                                      /* 0x90B0 */
    void *self_17cf4;                                                /* &0x17CF4 */
    field_cfg_t cfg[8];        /* per-field flag/mode/threshold; [0..3] frame1, [4..7] frame2 */
    uint8_t guard1, guard2;    /* re-arm guards */
} dfd_env_t;

/* (mask_hi, mask_lo) constants baked into the firmware, frame1 then frame2 */
static const uint32_t MASK_HI[8] = {4, 128, 0x4000, 1024, 1, 32, 0x1000, 256};
static const uint32_t MASK_LO[8] = {8, 64, 0x8000, 0x800, 2, 16, 0x2000, 512};

static void decode_frame(const dfd_env_t *e, uint32_t cmd, int base, uint32_t *word) {
    uint8_t frame[16];
    e->read_frame_82a8(1, cmd, frame);
    uint32_t w0 = frame[0] | (frame[1] << 8) | (frame[2] << 16) | ((uint32_t)frame[3] << 24);
    uint32_t w1 = frame[4] | (frame[5] << 8) | (frame[6] << 16) | ((uint32_t)frame[7] << 24);
    uint32_t w2 = frame[8] | (frame[9] << 8) | (frame[10] << 16) | ((uint32_t)frame[11] << 24);

    uint32_t f[4];
    f[0] = ((w1 & 0x7F) << 5) | (w0 >> 27);
    f[1] = (w1 >> 8) & 0xFFF;
    f[2] = w1 >> 20;
    f[3] = w2 & 0xFFF;

    for (int i = 0; i < 4; i++) {
        const field_cfg_t *c = &e->cfg[base + i];
        e->compare_17cb2(c->flag, c->mode, word, MASK_HI[base + i], MASK_LO[base + i], c->thr, f[i]);
    }
}

void dual_frame_decode_17cf4(const dfd_env_t *e) {
    uint32_t word = 0;

    if (*GATE1)
        decode_frame(e, 16, 0, &word);
    if (*GATE2)
        decode_frame(e, 17, 4, &word);

    /* publish status word, send, and conditionally re-arm (details of the global bookkeeping omitted) */
    e->send_17c4e();
    if (e->guard1 == 0 && e->guard2 == 0)
        e->arm_90b0(e->self_17cf4);
}
