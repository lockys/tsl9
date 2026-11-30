/* Readable C for original v4.1.60 0x14B3A.. and 0x14B50.. (image base 0x8000): the two far branches of the opcode-186
 * handler.
 *   0x14B3A (frame[0]==1): call 0x12660(), then send_dispatch(id, 186, frame, 1) (0x13E98).
 *   0x14B50 (val != 1 branch): only if val == 256 and frame[255] == 90; otherwise (frame[255]!=90) reply
 *     send_byte_189(id, 0) (0x14A34 tail), or (val!=256) do nothing. When accepted: save the 256-byte frame to the
 *     storage record *(gp+88) via copy (+76), call 0x12EE6(), svc_control(1,0) (0x1264E), arm_message2(id) (0x136D0),
 *     and schedule 0x960E after 100 ticks (0x9124).
 * Offline structural description only. */
#include <stdint.h>

typedef struct {
    void (*svc_control2)(void);                                                  /* 0x12660 */
    void (*send_dispatch)(uint32_t id, uint32_t channel, const void *src, uint32_t len);  /* 0x13E98 */
    void *(*copy)(void *dst, const void *src, uint32_t n);                       /* +76 */
    void (*act_12ee6)(void);                                                     /* 0x12EE6 */
    void (*svc_control)(uint32_t a0, uint32_t a1);                               /* 0x1264E */
    void (*arm_message2)(uint32_t id);                                           /* 0x136D0 */
    void (*schedule)(void (*fn)(void), uint32_t a1, uint32_t delay, uint32_t a3); /* 0x9124 */
    void (*cb_960e)(void);                                                       /* 0x960E */
    void (*send_byte_189)(uint32_t id, uint8_t val);                             /* 0x14A34 tail */
} c186_env_t;

void cmd_op186_frame1(const c186_env_t *e, uint32_t id, const uint8_t *frame) {
    e->svc_control2();
    e->send_dispatch(id, 186, frame, 1);
}

/* storage = *(gp+88) */
void cmd_op186_save(const c186_env_t *e, uint32_t id, uint8_t *frame, uint32_t val, uint8_t *storage) {
    if (val != 256)
        return;
    if (frame[255] != 90) {
        e->send_byte_189(id, 0);
        return;
    }
    e->copy(storage, frame, 256);          /* persist the preset */
    e->act_12ee6();
    e->svc_control(1, 0);
    e->arm_message2(id);
    e->schedule(e->cb_960e, 0, 100, 0);
}
