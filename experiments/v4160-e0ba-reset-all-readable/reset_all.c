/* Readable C for original v4.1.60 0xE0BA..0xE220 (image base 0x8000): global "turn everything off" sequence, a rate-limited
 * request and its scheduler. Offline structural description only. Every callee is an already-located function of this
 * image; they are modelled as an address-indexed call so the order is explicit. */
#include <stdint.h>

typedef struct {
    uint32_t (*call)(uint32_t addr, uint32_t a0, uint32_t a1, uint32_t a2);   /* jal to `addr`, returns a0 */
    uint32_t (*now)(void);                                                    /* 0x81B0 */
    void     (*timer_start)(uint32_t cb, uint32_t repeat, uint32_t interval, uint32_t arg); /* 0x9124 tail */
} ra_env_t;

/* 0xE0BA: unconditional resets first, then "if <getter> then <setter>(0...)" pairs, finally notify. */
void reset_all(const ra_env_t *e) {
    static const struct { uint32_t get, set; uint8_t nargs, a1, a2; } PAIRS[] = {
        { 0x8440, 0x17344, 2, 0, 0 }, { 0xA968, 0xA6AA, 0, 0, 0 }, { 0xD314, 0xD2EE, 1, 0, 0 }, { 0x181C4, 0x1811A, 3, 3, 1 },
        { 0xC35A, 0xBD6E, 1, 0, 0 },  { 0xCD44, 0xCC8C, 2, 0, 0 }, { 0xF7D2, 0xF796, 2, 0, 0 }, { 0xF6B0, 0xF688, 2, 0, 0 },
        { 0xF714, 0xF6EC, 2, 0, 0 },  { 0xF78C, 0xF750, 2, 0, 0 }, { 0xF6E2, 0xF6BA, 2, 0, 0 }, { 0xF746, 0xF71E, 2, 0, 0 },
        { 0xCC82, 0xCC78, 1, 0, 0 },  { 0xF67E, 0xF672, 1, 0, 0 },
    };
    e->call(0xBD00, 0, 0, 0);
    e->call(0xFA3C, 0, 0, 0);
    e->call(0xFD6A, 0, 0, 0);
    e->call(0xFA4A, 0, 0, 0);
    e->call(0xFAFE, 0, 0, 0);
    e->call(0xF838, 0, 0, 0);
    e->call(0xB5C6, 0, 0, 0);
    e->call(0xB242, 0, 0, 0);
    for (unsigned i = 0; i < sizeof PAIRS / sizeof PAIRS[0]; i++)
        if (e->call(PAIRS[i].get, 0, 0, 0)) e->call(PAIRS[i].set, 0, PAIRS[i].a1, PAIRS[i].a2);
    e->call(0x13D48, 0, 0, 0);
}

/* 0xE1A6: only for kind 1..4. last = u32 @GP+272. */
void request_limited(const ra_env_t *e, uint32_t kind, uint32_t *last) {
    if ((uint8_t)(kind - 1u) > 3u) return;
    if (e->call(0xD052, 0, 0, 0) != 4u || !e->call(0x8202, 0, 0, 0)) { e->call(0x9508, 0, 0, 0); return; }
    uint32_t t = e->now();
    if (t - *last > 1999u) { e->call(0xD05C, 3, 15, 1); e->call(0x9FC8, 0, 0, 0); }
    *last = t;
}

/* 0xE20C */
void reset_all_later(const ra_env_t *e) { e->timer_start(0xE0BAu, 0, 1000, 0); }
