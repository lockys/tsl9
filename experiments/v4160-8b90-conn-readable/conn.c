/* Readable C for original v4.1.60 0x8B6E..0x8C82 (image base 0x8000).
 * Two small connection-table handlers. Two slots at GP+148 (stride 4): byte @+0 (peer/channel), u16 @+2 (handle,
 * 0xFFFE = free). Slot handle ids mirror u16 @GP+150 / @GP+154. All callees are providers; none are executed. */
#include <stdint.h>

typedef struct {
    void (*notify_state)(uint32_t code, uint32_t len, const uint8_t *data);   /* *(0x40174) */
    void (*slot_cmd)(uint32_t slot_byte, uint32_t op);                          /* *(0x40050) */
    void (*slot_cfg)(uint32_t handle, const uint16_t *cfg, uint32_t slot_byte); /* *(0x400D8) */
    void (*unknown_handle)(uint32_t handle);                                    /* *(0x4017C) */
    void (*close_link)(uint32_t handle, uint32_t arg);                          /* 0x13E0E */
} providers_t;

/* 8B6E: report a state byte through *(0x40174)(773, 1, &b) */
void conn_report(const providers_t *p, uint8_t b) { p->notify_state(773u, 1u, &b); }

typedef struct { uint8_t slot_byte[2]; uint16_t handle[2]; } conn_t;   /* slot_byte@GP+148/152, handle@GP+150/154 */

/* 8B90: op = event kind, m = message (m[2] = sub-type, u16 at m+10 or m+4 = handle). */
void conn_event(const providers_t *p, conn_t *c, uint32_t op, const uint8_t *m) {
    if (op < 2u) return;
    if (op <= 3u) {                                            /* 8C3E */
        if (m[2] != 6) return;
        uint16_t h = (uint16_t)(m[4] | (m[5] << 8));
        int slot;
        if (c->handle[0] == h) slot = 0; else if (c->handle[1] == h) slot = 1; else return;
        c->handle[slot] = 0xFFFE;
        conn_report(p, 1);
        p->close_link(h, 0);
        return;
    }
    if (op != 4u || m[2] != 5) return;
    uint16_t h = (uint16_t)(m[10] | (m[11] << 8));
    int slot;
    if (c->handle[0] == 0xFFFE) slot = 0; else if (c->handle[1] == 0xFFFE) slot = 1;
    else { p->unknown_handle(h); return; }
    c->handle[slot] = h;
    p->slot_cmd(c->slot_byte[slot], 4u);
    uint16_t cfg = 247;
    p->slot_cfg(h, &cfg, c->slot_byte[slot]);
    conn_report(p, (uint8_t)((c->handle[0] == 0xFFFE ? 0 : (c->handle[1] == 0xFFFE ? 1 : 2)) < 2));
}
