/* Readable C for original v4.1.60 function at 0x8A56..0x8B6C (image base 0x8000).
 * The advertising / scan-response record writer: given a record key, it selects the advertising
 * (channel 0) or scan-response (channel 1) buffer, serializes a framed record into it, and notifies
 * the link layer via provider+80. It is the emitter that 0x82D2 calls (0x8A56 here). Offline
 * structural description only.
 *
 * Buffers live at BASE = 0x2000B18C, one per channel, stride 1062. Each channel has a small header
 * region at BASE + c*1062 (+2 = total length, +4 = 0) and the framed record at BASE + c*1062 + 6.
 */
#include <stdint.h>

#define BASE       0x2000B18Cu
#define CH_STRIDE  1062u
#define MAX_REC    1039u
#define FRAME_TAG  0x7F55u
#define KEY_NONE   0xFFFEu

extern uint16_t g_adv_key;       /* gp[150] */
extern uint16_t g_scanrsp_key;   /* gp[154] */
extern uint8_t  g_ch_handle[];   /* gp[148]; per-channel byte at gp[148 + c*4] */

typedef struct {
    /* returns 1 if the key is accepted for this channel */
    uint32_t (*accept_316)(uint32_t key, void *ctx);
    void     (*notify_80)(uint32_t handle, uint32_t flag);
    void     *ctx_gp128;          /* gp+128 */
} advrec_env_t;

void advrec_write_8a56(const advrec_env_t *env, uint32_t key, uint8_t tag_byte,
                       uint32_t reclen, const uint8_t *src) {
    if (reclen > MAX_REC) {
        return;
    }

    int channel = -1;
    if (g_adv_key == (uint16_t)key && (uint16_t)key != KEY_NONE) {
        if (env->accept_316(key, env->ctx_gp128) == 1u) {
            channel = 0;
        }
    }
    if (channel < 0 &&
        g_scanrsp_key == (uint16_t)key && (uint16_t)key != KEY_NONE) {
        if (env->accept_316(key, env->ctx_gp128) == 1u) {
            channel = 1;
        }
    }
    if (channel < 0) {
        return;
    }

    uint8_t *p = (uint8_t *)(BASE + (uint32_t)channel * CH_STRIDE);
    uint8_t *d = p + 6;                      /* framed record */

    d[0] = (uint8_t)(FRAME_TAG & 0xFF);      /* 0x55 */
    d[1] = (uint8_t)(FRAME_TAG >> 8);        /* 0x7F */
    d[2] = tag_byte;
    d[3] = (uint8_t)(reclen >> 8);
    d[4] = (uint8_t)(reclen & 0xFF);

    uint8_t csum = (uint8_t)((reclen & 0xFF) + tag_byte + ((reclen >> 8) & 0xFF));
    for (uint32_t i = 0; i < reclen; i++) {
        d[5 + i] = src[i];
        csum = (uint8_t)(csum + src[i]);
    }
    d[5 + reclen] = csum;

    uint16_t total = (uint16_t)(reclen + 6u);
    p[2] = (uint8_t)(total & 0xFF);          /* header: total length */
    p[3] = (uint8_t)(total >> 8);
    p[4] = 0;
    p[5] = 0;

    env->notify_80(g_ch_handle[channel * 4], 1);
}
