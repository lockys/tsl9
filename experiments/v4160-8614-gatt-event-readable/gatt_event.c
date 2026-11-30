/* Readable C for original v4.1.60 0x8614..0x888C (image base 0x8000): the connection/GATT event callback
 * registered by the init code at 0x8E88 (three times, one id per channel).
 *   ev      (a1) : event mask.  bit15 set -> packet-received event; otherwise bits 0..3 are transmit-side events.
 *   channel (a0) : channel id; matched against the slot bytes @GP+148 / @GP+152 (slot 0 / slot 1).
 * Returns ev with the handled bit cleared (0x8000 ^ ev for the packet path, 0 if no event was handled).
 * Slot records (1062 bytes at 0x2000B18C): byte0 = pending-chunk counter, u16@2 = queued frame length (0x8A56 builds it),
 * u16@4 = bytes already sent, frame bytes from +6. Per-slot chunk entries (8 bytes at 0x2000BDF8): u16@0 attribute,
 * u16@2 chunk length, u32@4 provider buffer. */
#include <stdint.h>

typedef struct {
    uint8_t *(*get_packet)(void);                                           /* *(0x4006C) */
    void     (*free_packet)(uint8_t *pkt);                                  /* *(0x40068) */
    void     (*handle_packet)(const uint8_t *data, uint32_t len);           /* *(0x4012C) */
    uint32_t (*link_ready)(uint32_t handle, void *gp128);                   /* *(0x4013C) */
    uint32_t (*mtu)(uint32_t handle);                                       /* *(0x400B8) */
    void     (*state_a)(uint32_t channel, uint32_t op);                     /* *(0x40050) */
    void     (*state_b)(uint32_t channel, uint32_t op, uint32_t arg);       /* *(0x40058) */
    uint8_t *(*alloc)(uint32_t handle, uint32_t kind, uint32_t len, uint32_t a, uint32_t b); /* *(0x40128) */
    void     (*copy)(uint8_t *dst, const uint8_t *src, uint32_t len);       /* *(0x4004C) */
    uint32_t (*send)(uint32_t handle, uint8_t *entry, uint32_t zero);       /* *(0x400D4) */
    void     (*rom_request)(uint32_t channel, uint32_t zero, const void *rom); /* *(0x401A4) */
    void     (*request)(uint32_t handle, uint32_t a, uint32_t b, uint32_t c, uint32_t d, uint32_t channel); /* *(0x401A8) */
} gatt_env_t;

typedef struct {
    uint8_t  channel[2];     /* GP+148, GP+152 */
    uint16_t handle[2];      /* GP+150, GP+154 */
    uint16_t attr;           /* GP+42 */
    uint8_t *rec[2];         /* slot records @0x2000B18C + i*1062 */
    uint8_t *ent[2];         /* chunk entries @0x2000BDF8 + i*8 (u16 attr, u16 chunk, u32 buf) */
    void    *gp128;
} gatt_state_t;

static uint16_t rd16(const uint8_t *p) { return (uint16_t)(p[0] | (p[1] << 8)); }
static void wr16(uint8_t *p, uint32_t v) { p[0] = (uint8_t)v; p[1] = (uint8_t)(v >> 8); }

uint32_t gatt_event(const gatt_env_t *e, gatt_state_t *s, uint32_t channel, uint32_t ev,
                    uint8_t **entry_buf /* u32 @entry+4, one per slot */, const void *rom_19de0) {
    if ((int16_t)ev < 0) {                                  /* packet received */
        uint8_t *pkt = e->get_packet();
        if (pkt) {
            if (pkt[0] == 176) e->handle_packet(pkt + 8, pkt[4]);
            e->free_packet(pkt);
        }
        return 0x8000u ^ ev;
    }
    if (ev & 8u) { e->rom_request(channel, 0, rom_19de0); return ev ^ 8u; }
    int slot;
    if (s->channel[0] == channel) slot = 0; else if (s->channel[1] == channel) slot = 1; else return 0;
    uint16_t handle = s->handle[slot];
    uint8_t *rec = s->rec[slot];
    uint8_t *ent = s->ent[slot];
    if (ev & 1u) {                                          /* start a transfer */
        uint16_t total = rd16(rec + 2), sent = rd16(rec + 4);
        if (e->link_ready(handle, s->gp128) == 1u) {
            uint16_t remain = (uint16_t)(total - sent);
            if ((int16_t)remain > 0) {
                uint16_t mtu = (uint16_t)(e->mtu(handle) - 3u);
                wr16(ent + 2, remain < mtu ? remain : mtu);   /* remain > 0 here, so the signed/unsigned compare agree */
                rec[0] = 10;
                e->state_a(channel, 2);
                return ev ^ 1u;
            }
        }
        wr16(rec + 2, 0);
        return ev ^ 1u;
    }
    if (ev & 2u) {                                          /* send next chunk */
        if (rec[0] == 0) { wr16(rec + 2, 0); return ev ^ 2u; }
        uint8_t *buf = e->alloc(handle, 27, rd16(ent + 2), 0, 0);
        entry_buf[slot] = buf;
        if (!buf) { rec[0]--; e->state_b(channel, 2, 2); return ev ^ 2u; }
        e->copy(buf, rec + 6 + rd16(rec + 4), rd16(ent + 2));
        int ok = (e->link_ready(handle, s->gp128) & 1u) != 0;
        if (ok) {
            wr16(ent, s->attr);
            ok = e->send(handle, ent, 0) == 0;
        }
        if (ok) {
            wr16(rec + 4, (uint32_t)rd16(rec + 4) + rd16(ent + 2));
            e->state_a(channel, 1);
        } else {
            e->handle_packet(ent, 27);                      /* original passes the entry as `data`, 27 as length */
            rec[0]--;
            e->state_b(channel, 2, 2);
        }
        return ev ^ 2u;
    }
    if (ev & 4u) { e->request(handle, 12, 24, 0, 200, channel); return ev ^ 4u; }
    return 0;
}
