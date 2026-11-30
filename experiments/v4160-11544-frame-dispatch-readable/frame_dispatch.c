/* Readable C for original v4.1.60 0x11544.. (image base 0x8000): the frame-type dispatcher. It reads frame[2] as a
 * type (0..16) and routes through the 17-entry ROM jump table at 0x1A548. Most types do nothing (the common return);
 * a few run a handler. The large handlers (types 5, 6, 13) live in their own batches. Offline structural
 * description only. */
#include <stdint.h>

typedef struct {
    void     (*table_scan)(void);                            /* 0x10DCC */
    void     (*conn_register)(uint8_t tag, const uint8_t *key); /* 0x11266 */
    void     (*adv_parse)(const uint8_t *frame);             /* 0x11570 (type 13) */
    void     (*case5)(const uint8_t *frame);                 /* 0x1184C (type 5) */
    void     (*case6)(const uint8_t *frame);                 /* 0x11948 (type 6) */
    void     (*p80)(uint8_t hb, uint32_t a1);                /* +80 */
    void     (*p88)(uint8_t hb, uint32_t a1, uint32_t a2);   /* +88 */
} fd_env_t;

/* `flag_bfe1` is RAM 0x2000BFE1, `hb` is RAM 0x2000BFD4. */
void frame_dispatch(const fd_env_t *e, const uint8_t *frame, uint8_t flag_bfe1, uint8_t hb) {
    uint8_t type = frame[2];
    if (type > 16) return;
    switch (type) {
    case 0:
        e->table_scan();
        break;
    case 1:
        if (flag_bfe1) {
            e->p80(hb, 8);
            e->p88(hb, 16, 0xC80);
        } else {
            e->table_scan();
        }
        break;
    case 5:
        e->case5(frame);
        break;
    case 6:
        e->case6(frame);
        break;
    case 13:
        e->adv_parse(frame);
        break;
    case 16:
        e->conn_register(frame[4], frame + 5);
        break;
    default:            /* 2,3,4,7,8,9,10,11,12,14,15: common return, no action */
        break;
    }
}
