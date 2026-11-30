/* Readable C for original v4.1.60 0x14288.. opcode-163 body (image base 0x8000): the connection/frame handler reached
 * for opcode 163 (opcode 162 is routed elsewhere, to 0x149FC). It only proceeds when the value argument is 76:
 *   1. Allocate a 76-byte scratch object (+112) and copy the 76-byte input frame into it; allocation failure fails.
 *   2. Validity = (0x92F2(scratch+4, 14) == 0).
 *   3. Require bytes scratch[36..39] to be printable ASCII [32..126]; a non-printable byte fails (to 0x14A1E).
 *   4. Free the scratch (+104). If not valid, fail (to 0x14A24).
 *   5. Apply the frame to the active record (*(gp+84)): if ((record[3]^frame[27])&16) call 0x9B02((frame[27]>>4)&1);
 *      if ((record[0]^frame[24])&7) call 0xFA3C(); copy frame[24..39]->record[0..15] and frame[59..74]->record[96..
 *      111]; transmit via 0x13138; schedule 0x960E after 100 ticks; run the tick handler 0x13DD4; and if the updated
 *      record[4] has bit 3 set, call 0xE20C().
 * Offline structural description only. */
#include <stdint.h>
#include <stddef.h>

typedef struct {
    void   *(*alloc)(uint32_t n);                          /* +112 */
    void   *(*copy)(void *dst, const void *src, uint32_t n);/* +76 */
    void    (*free)(void *p);                              /* +104 */
    uint32_t (*validate)(const void *p, uint32_t n);       /* 0x92F2 */
    void    (*adjust_a)(uint32_t a0);                      /* 0x9B02 */
    void    (*adjust_b)(void);                             /* 0xFA3C */
    void    (*transmit)(void);                             /* 0x13138 */
    void    (*schedule)(void (*fn)(void), uint32_t a1, uint32_t delay, uint32_t a3);  /* 0x9124 */
    void    (*tick)(uint32_t a0);                          /* 0x13DD4 */
    void    (*extra)(void);                                /* 0xE20C */
    void    (*fn_960e)(void);                              /* 0x960E */
    void    (*fail)(void);                                 /* 0x14A24 */
    void    (*fail_unprintable)(void);                     /* 0x14A1E */
} c163_env_t;

void cmd_op163(const c163_env_t *e, uint32_t id, uint8_t *frame, uint32_t val, uint8_t *record) {
    (void)id;
    if (val != 76) { e->fail(); return; }

    uint8_t *scratch = (uint8_t *)e->alloc(76);
    if (scratch == NULL) { e->fail(); return; }
    e->copy(scratch, frame, 76);

    int valid = (e->validate(scratch + 4, 14) == 0);

    for (int i = 36; i < 40; i++) {
        if ((uint8_t)(scratch[i] - 32) > 94u) { e->fail_unprintable(); return; }
    }
    e->free(scratch);
    if (!valid) { e->fail(); return; }

    if (((record[3] ^ frame[27]) & 16) != 0)
        e->adjust_a((frame[27] >> 4) & 1u);
    if (((record[0] ^ frame[24]) & 7) != 0)
        e->adjust_b();

    e->copy(record + 0, frame + 24, 16);
    e->copy(record + 96, frame + 59, 16);
    e->transmit();
    e->schedule(e->fn_960e, 0, 100, 0);
    e->tick(0);

    if ((record[4] & 8) != 0)   /* record[4] was just overwritten by frame[28] */
        e->extra();
}
