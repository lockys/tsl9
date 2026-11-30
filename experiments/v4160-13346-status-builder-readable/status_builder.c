/* Readable C for original v4.1.60 0x13346..0x135E4 (image base 0x8000): builds and sends a per-entry status/telemetry
 * record for each of the two slots in the table at RAM 0x2000C794. For every active slot it polls ~24 state queries
 * and packs each result as a bit (or small field) into a 76-byte buffer, splices in two 16-byte slices of the active
 * record (pointed to by *(gp+84)), and hands the buffer to the sender 0x8A56 (channel 160, length 76). Slots marked
 * empty (id == 0xFFFE) or busy (flag byte != 0) are skipped; slots present but inactive send a zeroed record. Offline
 * structural description only. */
#include <stdint.h>

typedef struct { uint16_t id; uint8_t active; uint8_t busy; } slot_t;   /* table entry: +2 id, +4 active, +5 busy */

typedef struct {
    void   (*fill)(void *dst, uint32_t v, uint32_t n);        /* +72 */
    void   (*copy)(void *dst, const void *src, uint32_t n);   /* +76 */
    void   (*get_addr)(uint32_t *lo, uint32_t *hi);           /* 0x9E84: device address pair */
    void   (*prep)(void);                                     /* 0x92BA: side effect, result unused */
    const void *(*status_blob)(void);                         /* 0xD1A8: 19-byte status blob pointer */
    /* single-bit / small-field state queries, in packing order */
    uint32_t (*q_fa2a)(void), (*q_b1b0)(void), (*q_fa36)(void);
    uint32_t (*q_a968)(void), (*q_d314)(void), (*q_d3e8)(void), (*q_181c4)(void);
    uint32_t (*q_b5b4)(void), (*q_c35a)(void), (*q_cd44)(void);
    uint32_t (*q_8440)(void), (*q_f6b0)(void), (*q_f714)(void), (*q_f6e2)(void), (*q_f746)(void);
    uint32_t (*q_8202)(void), (*q_f992)(void);
    uint32_t (*q_821e)(uint32_t idx);     /* 0x821E(idx) */
    uint32_t (*q_171ba)(void);            /* 16-bit field */
    uint32_t (*q_829e)(void);
    void   (*send)(uint32_t id, uint32_t channel, const void *buf, uint32_t len);   /* 0x8A56 */
} sb_env_t;

#define TABLE 0x2000C794u
#define EMPTY 0xFFFEu

/* gp-relative globals: gp[356], gp[357], and *(gp+84) = active record pointer */
void status_build_send(const sb_env_t *e, const slot_t *table, const uint8_t *record,
                       uint8_t gp356, uint8_t gp357) {
    uint32_t alo, ahi;
    uint8_t  B[76];

    e->get_addr(&alo, &ahi);
    e->prep();
    e->fill(B, 0, 76);
    B[0] = 0;
    B[1] = (uint8_t)(alo);
    B[2] = (uint8_t)(alo >> 8);
    e->copy(B + 40, e->status_blob(), 19);   /* header: 19-byte status blob into +40..58 */

    for (int s = 0; s < 2; s++) {
        const slot_t *ent = &table[s];
        if (ent->id == EMPTY || ent->busy != 0)
            continue;                        /* empty / busy -> no record for this slot */

        B[3] = 1;                            /* "present" bit, set for every present slot */

        if (ent->active == 0) {
            /* present but inactive: send a zeroed record (present bit and id kept) */
            B[18] = 0; B[19] = 0;
            e->fill(B + 24, 0, 16);
            e->fill(B + 59, 0, 16);
        } else {
            /* B[3]: present bit + three queries + gp357 nibble */
            uint8_t b3 = B[3];
            b3 = (uint8_t)((e->q_fa2a() << 1) | b3);
            b3 = (uint8_t)((e->q_b1b0() << 2) | b3);
            b3 = (uint8_t)(((uint32_t)gp357 << 4) | (e->q_fa36() << 3) | b3);
            B[3] = b3;

            /* B[18]: eight bits */
            uint8_t b18 = (uint8_t)e->q_a968();
            b18 = (uint8_t)((e->q_d314() << 1) | b18);
            b18 = (uint8_t)((e->q_d3e8() << 2) | b18);
            b18 = (uint8_t)(((e->q_181c4() << 3) & 0x08) | b18);
            b18 = (uint8_t)(((e->q_181c4() << 3) & 0x10) | b18);
            b18 = (uint8_t)((e->q_b5b4() << 5) | b18);
            b18 = (uint8_t)((e->q_c35a() << 6) | b18);
            b18 = (uint8_t)((e->q_cd44() << 7) | b18);
            B[18] = b18;

            /* B[19]: seven bits + a derived top bit */
            uint8_t b19 = (uint8_t)e->q_8440();
            b19 = (uint8_t)((e->q_f6b0() << 1) | b19);
            b19 = (uint8_t)((e->q_f714() << 2) | b19);
            b19 = (uint8_t)((e->q_f6e2() << 3) | b19);
            b19 = (uint8_t)((e->q_f746() << 4) | b19);
            b19 = (uint8_t)((e->q_8202() << 5) | b19);
            b19 = (uint8_t)((e->q_f992() << 6) | b19);
            uint8_t top = (e->q_821e(0) != 0) ? 0u : (uint8_t)(((record[4] >> 3) ^ 1u) & 1u);
            b19 = (uint8_t)((top << 7) | b19);
            B[19] = b19;

            /* B[20..21]: 16-bit field */
            uint32_t h = e->q_171ba();
            B[20] = (uint8_t)h;
            B[21] = (uint8_t)(h >> 8);

            /* B[22]: gp356 top bit + 5-bit field */
            B[22] = (uint8_t)(((uint32_t)gp356 << 7) | (e->q_829e() & 31u));

            /* B[23]: three bits */
            uint8_t b23 = (uint8_t)e->q_821e(0);
            b23 = (uint8_t)((e->q_821e(1) << 1) | b23);
            b23 = (uint8_t)((e->q_821e(2) << 2) | b23);
            B[23] = b23;

            /* record slices */
            e->copy(B + 24, record + 0, 16);
            e->copy(B + 59, record + 96, 16);
        }

        e->send(ent->id, 160, B, 76);
    }
}
