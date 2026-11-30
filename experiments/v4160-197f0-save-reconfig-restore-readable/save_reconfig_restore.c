/* Readable C for original v4.1.60 0x197F0..0x1995A (image base 0x8000): save -> reconfigure -> restore a peripheral.
 * It snapshots 16 config registers (two in the 0x40021000 block, fourteen in the 0x40012400 block), runs a fixed
 * reconfiguration sequence on the 0x40012400 peripheral (including a poll-until-ready loop), then writes every saved
 * register back to its original location and returns a value captured mid-sequence. Net effect on the 16 snapshotted
 * registers is identity (they are preserved across the reconfigure). Offline structural description only. */
#include <stdint.h>

#define R21004 ((volatile uint32_t *)0x40021004u)
#define R21018 ((volatile uint32_t *)0x40021018u)
#define B      0x40012400u
#define REG(off) ((volatile uint32_t *)(B + (off)))

/* 32-byte descriptor passed to 0x1892E (fields the firmware materializes; rest zeroed). */
typedef struct {
    uint32_t w0, w1, w2;
    uint32_t mode;   /* = 0xE0000 */
    uint32_t w4;
    uint32_t flag;   /* low byte = 1 */
    uint32_t w6, w7;
} desc_t;

typedef struct {
    void (*memset32)(void *dst, int val, uint32_t n);          /* 0x8520 */
    void (*c19124)(uint32_t a0, uint32_t a1);                  /* 0x19124(512, 1) */
    void (*c1908c)(uint32_t a0);                               /* 0x1908C(0xC000) */
    void (*c188e2)(uint32_t base);                             /* 0x188E2(base) */
    void (*c1892e)(uint32_t base, const desc_t *d);            /* 0x1892E(base, &desc) */
    void (*c18986)(uint32_t base, uint32_t a1);                /* 0x18986(base, 1) */
    void (*c18a98)(uint32_t base, uint32_t a1);                /* 0x18A98(base, 1) */
    void (*c18a6e)(uint32_t a0);                               /* 0x18A6E(1) */
    void (*c189ae)(uint32_t base, uint32_t a1, uint32_t a2, uint32_t a3); /* 0x189AE(base,16,1,7) */
    void (*c18996)(uint32_t base, uint32_t a1);                /* 0x18996(base, 1) */
    uint32_t (*c18a8e)(uint32_t base, uint32_t a1);            /* 0x18A8E(base, 2) -> poll */
    uint32_t (*c18a66)(uint32_t base);                         /* 0x18A66(base) -> result */
} srr_env_t;

uint32_t save_reconfig_restore_197f0(const srr_env_t *e) {
    /* ---- snapshot ---- */
    uint32_t s_21018 = *R21018, s_21004 = *R21004;
    uint32_t s04 = *REG(4),  s08 = *REG(8),  s44 = *REG(44), s48 = *REG(48);
    uint32_t s52 = *REG(52), s12 = *REG(12), s16 = *REG(16), s20 = *REG(20);
    uint32_t s24 = *REG(24), s28 = *REG(28), s32 = *REG(32), s36 = *REG(36);
    uint32_t s40 = *REG(40), s56 = *REG(56);

    /* ---- reconfigure the 0x40012400 peripheral ---- */
    desc_t d;
    e->memset32(&d, 0, 32);

    e->c19124(512, 1);
    e->c1908c(0xC000u);
    e->c188e2(B);

    d.w0 = d.w1 = d.w2 = d.w4 = d.w6 = d.w7 = 0;
    d.mode = 0xE0000u;
    d.flag = 1;
    e->c1892e(B, &d);

    e->c18986(B, 1);
    e->c18a98(B, 1);
    e->c18a6e(1);
    e->c189ae(B, 16, 1, 7);
    e->c18996(B, 1);

    while (e->c18a8e(B, 2) == 0) {
        /* poll until the peripheral reports ready */
    }

    uint32_t result = e->c18a66(B);
    e->c188e2(B);

    /* ---- restore every snapshotted register ---- */
    *R21018 = s_21018; *R21004 = s_21004;
    *REG(4) = s04; *REG(8) = s08; *REG(44) = s44; *REG(48) = s48;
    *REG(52) = s52; *REG(12) = s12; *REG(16) = s16; *REG(20) = s20;
    *REG(24) = s24; *REG(28) = s28; *REG(32) = s32; *REG(36) = s36;
    *REG(40) = s40; *REG(56) = s56;

    return result;
}
