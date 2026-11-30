/* Readable C for original v4.1.60 0x137C0..0x13B4A (image base 0x8000): builds a 33-byte status/telemetry record from
 * ~30 state queries (packed as variable-width bit-fields across three little-endian words, a halfword, two spliced
 * sub-records, and a run of bytes), then sends it via 0x8A56 (channel 176, length 33) for each active slot in the
 * table at RAM 0x2000C794. If the pending-clear flag table[0] is set, the function returns immediately without
 * building or sending. A sibling of 0x13346 with wider fields. Offline structural description only. */
#include <stdint.h>

typedef struct {
    void   (*fill)(void *dst, uint32_t v, uint32_t n);          /* +72 */
    const void *(*sub4)(void);                                  /* 0xD190: 4-byte sub-record pointer */
    const void *(*sub5)(void);                                  /* 0xD754: 5-byte sub-record pointer */
    void  *(*copy)(void *dst, const void *src, uint32_t n);     /* +76 */
    void   (*send)(uint32_t id, uint32_t channel, const void *buf, uint32_t len);  /* 0x8A56 */
    /* queries, each returning a small integer, in packing order */
    uint32_t (*q10402)(void), (*qd052)(void), (*qa9bc)(void), (*qb082)(void), (*qe058)(void);
    uint32_t (*qa976)(void), (*qd4e0)(void), (*q100f6)(void);
    uint32_t (*qf65c)(void), (*qdee2)(void), (*qf992)(void), (*qc462)(void), (*qe038)(void), (*q1008a)(void);
    uint32_t (*qd048)(void), (*q10130)(uint32_t idx), (*q100c8)(void);
    uint32_t (*qd322)(void), (*q10408)(void), (*q81f8)(void);
    uint32_t (*qb3ee)(void), (*qb3f8)(void), (*qb3da)(void), (*qb3e4)(void);
    uint32_t (*qd472)(void), (*qd468)(void), (*qd4ea)(void), (*qab68)(void), (*qab72)(void);
} sb2_env_t;

typedef struct { uint16_t id; uint8_t active; uint8_t flag; } slot_t;  /* +2 id, +4 active, +5 flag */

static uint32_t rw(const uint8_t *B, int o){ return B[o]|(B[o+1]<<8)|(B[o+2]<<16)|((uint32_t)B[o+3]<<24); }
static void     ww(uint8_t *B, int o, uint32_t v){ B[o]=(uint8_t)v; B[o+1]=(uint8_t)(v>>8); B[o+2]=(uint8_t)(v>>16); B[o+3]=(uint8_t)(v>>24); }
static uint16_t rh(const uint8_t *B, int o){ return (uint16_t)(B[o]|(B[o+1]<<8)); }
static void     wh(uint8_t *B, int o, uint16_t v){ B[o]=(uint8_t)v; B[o+1]=(uint8_t)(v>>8); }

/* table at 0x2000C794; table[0] is the pending-clear flag; dee2_hw is lhu at RAM 0x2000C24C. */
void status2_build_send(const sb2_env_t *e, const slot_t *table,
                        const uint8_t *pending_flag, uint16_t dee2_hw) {
    if (*pending_flag != 0)
        return;

    uint8_t B[33];
    e->fill(B, 0, 33);

    /* word @0 */
    ww(B,0,(rw(B,0)&0xFFFFFE00u)|(e->q10402()&0x1FFu));
    ww(B,0,(rw(B,0)&0xFFFFF1FFu)|((e->qd052()&7u)<<9));
    ww(B,0,(rw(B,0)&0xFFFFCFFFu)|((e->qa9bc()&3u)<<12));
    ww(B,0,(rw(B,0)&0xFFFF3FFFu)|((e->qb082()&3u)<<14));
    ww(B,0,(rw(B,0)&0xFFF0FFFFu)|((e->qe058()&15u)<<16));
    B[2]=(uint8_t)((e->qa976()<<4)|B[2]);
    ww(B,0,(rw(B,0)&0x80FFFFFFu)|((e->qd4e0()&127u)<<24));
    ww(B,0,((rw(B,0)<<1)>>1)|((e->q100f6()&1u)<<31));

    /* word @4 */
    ww(B,4,(rw(B,4)&0xFFFFFFFEu)|(e->qf65c()==0?1u:0u));
    { uint32_t d=e->qdee2()&1u, b2=((uint32_t)(dee2_hw>>14)^1u)&1u;
      ww(B,4,(rw(B,4)&0xFFFFFFF9u)|(d<<1)|(b2<<2)); }
    ww(B,4,(rw(B,4)&0xFFFFFFF7u)|((e->qf992()&1u)<<3));
    ww(B,4,(rw(B,4)&0xFFFFFFEFu)|((e->qc462()&1u)<<4));
    ww(B,4,(rw(B,4)&0xFFFFFFDFu)|((e->qe038()&1u)<<5));
    ww(B,4,(rw(B,4)&0x3Fu)|(e->q1008a()<<6));

    /* sub-record @8 (4 bytes) */
    e->copy(B+8, e->sub4(), 4);

    /* byte+word @12 */
    B[12]=(uint8_t)e->qd048();
    ww(B,12,(rw(B,12)&0xFFF800FFu)|((e->q10130(1)&0x7FFu)<<8));
    ww(B,12,(rw(B,12)&0xC007FFFFu)|((e->q10130(0)&0x7FFu)<<19));
    uint32_t c=e->q100c8()&0xFFFFu;
    ww(B,12,((rw(B,12)<<2)>>2)|((c&3u)<<30));

    /* halfword @16 */
    wh(B,16,(uint16_t)((rh(B,16)&0xF000u)|((c>>2)&0xFFFu)));
    wh(B,16,(uint16_t)((rh(B,16)&0xCFFFu)|((e->qd322()&3u)<<12)));
    wh(B,16,(uint16_t)((rh(B,16)&0xBFFFu)|((e->q10408()&1u)<<14)));
    wh(B,16,(uint16_t)((rh(B,16)&0x7FFFu)|((e->q81f8()&1u)<<15)));

    /* sub-record @18 (5 bytes) */
    e->copy(B+18, e->sub5(), 5);

    /* bytes @23.. */
    { uint32_t v=e->qb3ee(); B[23]=(uint8_t)v; B[24]=(uint8_t)((B[24]&0xFC)|((v>>8)&3)); }
    { uint32_t v=e->qb3f8(); B[24]=(uint8_t)((B[24]&3)|((v&63)<<2)); B[25]=(uint8_t)((B[25]&0xE0)|((v>>6)&31)); }
    { uint32_t v=e->qb3da(); B[25]=(uint8_t)((B[25]&31)|((v&7)<<5)); B[26]=(uint8_t)(v>>3); }
    B[27]=(uint8_t)e->qb3e4();
    { uint32_t v=e->qd472(); B[30]=(uint8_t)((B[30]&63)|((v&3)<<6)); B[31]=(uint8_t)((B[31]&0x80)|((v>>2)&127)); }
    { uint32_t v=e->qd468(); B[28]=(uint8_t)v; B[29]=(uint8_t)((B[29]&0xF0)|((v>>8)&15)); }
    { uint32_t v=e->qd4ea(); B[29]=(uint8_t)((B[29]&15)|((v&15)<<4)); B[30]=(uint8_t)((B[30]&0xC0)|((v>>4)&63)); }
    { uint32_t v=e->qab68(); B[31]=(uint8_t)((B[31]&127)|((v&1)<<7)); B[32]=(uint8_t)((B[32]&0xF0)|((v>>1)&15)); }
    { uint32_t v=e->qab72(); B[32]=(uint8_t)((B[32]&15)|((v<<4)&0xF0)); }

    for (int s = 0; s < 2; s++) {
        const slot_t *ent = &table[s];
        if (ent->id != 0xFFFEu && ent->flag == 1 && ent->active != 0)
            e->send(ent->id, 176, B, 33);
    }
}
