/* Readable C for original v4.1.60 0x19B56..0x19BD2 (image base 0x8000): the subsystem init routine.
 * It runs a fixed ordered sequence of sub-calls with constant arguments, then builds a 4-word config descriptor on
 * the stack and hands it to provider +116:
 *   0x19142(0x18000000, 1); 0x19076(1); 0x190C6(1); 0x1909E(0); 0x190DA(512); 0x190E6(1);
 *   0x19272(); 0x19272(); 0x19248(1); 0x19272(); 0x19220(0); 0x19272(); 0x197B8();
 *   descriptor = { fn=0x191C6, 0xFFFFFFFF, 0x3E83E80, 0 };  provider+116(&descriptor);
 * The fn pointer 0x191C6 is formed by a PC-relative auipc/addi pair. Offline structural description only. */
#include <stdint.h>

typedef struct {
    uint32_t fn;      /* 0x191C6 (PC-relative code pointer) */
    uint32_t limit;   /* 0xFFFFFFFF */
    uint32_t period;  /* 0x3E83E80 */
    uint32_t zero;    /* 0 */
} init_desc_t;

typedef struct {
    void (*c19142)(uint32_t a0, uint32_t a1);  /* 0x19142(0x18000000, 1) */
    void (*c19076)(uint32_t a0);               /* 0x19076(1) */
    void (*c190c6)(uint32_t a0);               /* 0x190C6(1) */
    void (*c1909e)(uint32_t a0);               /* 0x1909E(0) */
    void (*c190da)(uint32_t a0);               /* 0x190DA(512) */
    void (*c190e6)(uint32_t a0);               /* 0x190E6(1) */
    void (*c19272)(void);                      /* 0x19272() x4 */
    void (*c19248)(uint32_t a0);               /* 0x19248(1) */
    void (*c19220)(uint32_t a0);               /* 0x19220(0) */
    void (*c197b8)(void);                      /* 0x197B8() -> 0x1929A(3) */
    void (*prov116)(const init_desc_t *d);     /* provider +116 */
    void *fn_191c6;                            /* &0x191C6 */
} si_env_t;

void subsystem_init_19b56(const si_env_t *e) {
    e->c19142(0x18000000u, 1);
    e->c19076(1);
    e->c190c6(1);
    e->c1909e(0);
    e->c190da(512);
    e->c190e6(1);
    e->c19272();
    e->c19272();
    e->c19248(1);
    e->c19272();
    e->c19220(0);
    e->c19272();
    e->c197b8();

    init_desc_t d;
    d.fn = (uint32_t)(uintptr_t)e->fn_191c6;  /* 0x191C6 */
    d.limit = 0xFFFFFFFFu;
    d.period = 0x3E83E80u;
    d.zero = 0;
    e->prov116(&d);
}
