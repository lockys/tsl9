/* Readable C for original v4.1.60 0x131C2..0x13308 (image base 0x8000): restores six preset blocks from the storage
 * region (0x8077500..0x8077A00) into their RAM working blocks, and for each, if the stored copy is not marked valid,
 * rebuilds the default via the matching preset builder (all reconstructed in sibling batches). Offline structural
 * description only. */
#include <stdint.h>

typedef struct {
    void (*copy)(void *dst, const void *src, uint32_t n);    /* +76 */
    /* preset builders (each also re-transmits the block it rebuilds) */
    void (*preset6_init)(void);   /* 0x1316A: tag block 0x2000C29C */
    void (*preset_init)(void);    /* 0x12E86: block 0x2000C494 */
    void (*preset2_init)(void);   /* 0x12F18: block 0x2000C30C */
    void (*preset3_init)(void);   /* 0x12F7A: block 0x2000C594 */
    void (*preset4_init)(void);   /* 0x13084: block 0x2000C694 */
    void (*preset5_init)(void);   /* 0x13108: block 0x2000C40C */
} rp_env_t;

#define VALID 90u   /* sentinel marker byte written at the end of a well-formed preset */

/* RAM working blocks and their storage backups */
#define A_RAM 0x2000C29Cu
#define A_STO 0x08077A00u
#define B_RAM 0x2000C494u
#define B_STO 0x08077900u
#define C_RAM 0x2000C30Cu
#define C_STO 0x08077800u
#define D_RAM 0x2000C594u
#define D_STO 0x08077700u
#define E_RAM 0x2000C694u
#define E_STO 0x08077600u
#define F_RAM 0x2000C40Cu
#define F_STO 0x08077500u

void restore_presets(const rp_env_t *e) {
    uint8_t *A = (uint8_t *)A_RAM;
    uint8_t *B = (uint8_t *)B_RAM;
    uint8_t *C = (uint8_t *)C_RAM;
    uint8_t *D = (uint8_t *)D_RAM;
    uint8_t *E = (uint8_t *)E_RAM;
    uint8_t *F = (uint8_t *)F_RAM;

    /* Slot A: a 112-byte tag block. Valid if bytes [12..15] are all printable ASCII [32..126]. */
    e->copy(A, (const void *)A_STO, 112);
    for (int i = 0; i < 4; i++) {
        if ((uint8_t)(A[12 + i] - 32) > 94u) {   /* out of [32,126] -> not a valid tag */
            e->preset6_init();
            break;
        }
    }

    /* Slots B..E: 256-byte blocks, valid when block[255] == 90. */
    e->copy(B, (const void *)B_STO, 256);
    if (B[255] != VALID) e->preset_init();

    e->copy(C, (const void *)C_STO, 256);
    if (C[255] != VALID) e->preset2_init();

    e->copy(D, (const void *)D_STO, 256);
    if (D[255] != VALID) e->preset3_init();

    e->copy(E, (const void *)E_STO, 256);
    if (E[255] != VALID) e->preset4_init();

    /* Slot F: a 133-byte block, valid when block[132] == 90. */
    e->copy(F, (const void *)F_STO, 133);
    if (F[132] != VALID) e->preset5_init();   /* tail call in the original */
}
