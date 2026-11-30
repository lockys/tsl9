/* Readable C for original v4.1.60 0x09508..0x0954C (image base 0x8000): allocate a config struct, fill in its default
 * parameters, and register it. It allocates a kind-3 object via 0x9410, stores the pointer in the global at
 * 0x2000BECC, and — if the allocation succeeded — initialises seven 16-bit parameter fields to their defaults and
 * tail-calls 0x93AA to register/process the struct. Offline structural description only. */
#include <stdint.h>
#include <stddef.h>

typedef struct {
    uint16_t f0;   /* +0  = 435 */
    uint16_t f2;   /* +2  = 80  */
    uint16_t f4;   /* +4  = 80  */
    uint16_t f6;   /* +6  = 435 */
    uint16_t f8;   /* +8  = 130 */
    uint16_t f10;  /* +10 = 0   */
    uint16_t f12;  /* +12 = 0   */
} cfg3_t;

typedef struct {
    void *(*alloc_9410)(uint32_t kind);  /* 0x9410 */
    void (*register_93aa)(cfg3_t *cfg);  /* 0x93AA (tail) */
    cfg3_t **slot;                       /* &[0x2000BECC] */
} ca_env_t;

void cfg_alloc_init_09508(const ca_env_t *e) {
    cfg3_t *cfg = (cfg3_t *)e->alloc_9410(3);
    *e->slot = cfg;
    if (cfg == 0)
        return;

    cfg->f0 = 435;
    cfg->f2 = 80;
    cfg->f4 = 80;
    cfg->f6 = 435;
    cfg->f8 = 130;
    cfg->f10 = 0;
    cfg->f12 = 0;

    e->register_93aa(cfg);   /* tail call */
}
