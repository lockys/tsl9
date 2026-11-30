/* Readable C for original v4.1.60 0x14B8C.. opcode-185 handler (image base 0x8000): a 4-way handler on frame[0]
 * (requires val > 1; other frame[0] values do nothing). All branches first call 0x17B92().
 *   frame[0]==0: arm_message3(id, frame[1], 0) (0x13740).
 *   frame[0]==1: if 0x17B92()==0 reply send_byte(id, 185, 255); else require val==258 and frame[257]==90 (else
 *                send_byte_189(id, 0)); then persist the 256-byte preset frame+2 into *(gp+104) (frame[1]!=0, then
 *                transmit 0x13052) or *(gp+100) (frame[1]==0, then 0x12F48); schedule 0x960E after 100 ticks; and
 *                arm_message3(id, frame[1], 0).
 *   frame[0]==2: if 0x17B92()==0 reply send_byte(id, 185, 255); else require frame[2]<=35; then 0x1798A(frame[1]) and
 *                reply send_byte(id, 187, 1).
 *   frame[0]==3: rebuild a preset (0x13084 if frame[1]!=0 else 0x12F7A); schedule 0x960E after 100 ticks; and
 *                arm_message3(id, frame[1], 0).
 * Offline structural description only. */
#include <stdint.h>

typedef struct {
    uint32_t (*q17b92)(void);                                     /* 0x17B92 */
    void (*arm_message3)(uint32_t id, uint32_t sel, uint32_t force);  /* 0x13740 */
    void (*send_byte)(uint32_t id, uint32_t channel, uint8_t val); /* 0x13F66 */
    void (*send_byte_189)(uint32_t id, uint8_t val);              /* 0x13F7E */
    void *(*copy)(void *dst, const void *src, uint32_t n);        /* +76 */
    void (*transmit_13052)(void);                                 /* 0x13052 */
    void (*act_12f48)(void);                                      /* 0x12F48 */
    void (*preset_13084)(void);                                   /* 0x13084 */
    void (*preset_12f7a)(void);                                   /* 0x12F7A */
    void (*schedule)(void (*fn)(void), uint32_t a1, uint32_t delay, uint32_t a3); /* 0x9124 */
    void (*cb_960e)(void);                                        /* 0x960E */
    void (*act_1798a)(uint32_t a0);                               /* 0x1798A */
} c185_env_t;

/* store104 = *(gp+104), store100 = *(gp+100) */
void cmd_op185(const c185_env_t *e, uint32_t id, uint8_t *frame, uint32_t val,
               uint8_t *store100, uint8_t *store104) {
    if (val <= 1)
        return;

    switch (frame[0]) {
    case 0:
        e->q17b92();
        e->arm_message3(id, frame[1], 0);
        return;

    case 1:
        if (e->q17b92() == 0) { e->send_byte(id, 185, 255); return; }
        if (val != 258) return;
        if (frame[257] != 90) { e->send_byte_189(id, 0); return; }
        if (frame[1] != 0) {
            e->copy(store104, frame + 2, 256);
            e->transmit_13052();
        } else {
            e->copy(store100, frame + 2, 256);
            e->act_12f48();
        }
        e->schedule(e->cb_960e, 0, 100, 0);
        e->arm_message3(id, frame[1], 0);
        return;

    case 2:
        if (e->q17b92() == 0) { e->send_byte(id, 185, 255); return; }
        if (frame[2] > 35) return;
        e->act_1798a(frame[1]);
        e->send_byte(id, 187, 1);
        return;

    case 3:
        e->q17b92();
        if (frame[1] != 0) e->preset_13084();
        else               e->preset_12f7a();
        e->schedule(e->cb_960e, 0, 100, 0);
        e->arm_message3(id, frame[1], 0);
        return;

    default:
        return;
    }
}
