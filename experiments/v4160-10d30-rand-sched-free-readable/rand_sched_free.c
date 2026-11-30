/* Readable C for original v4.1.60 0x10D30..0x10D5E and 0x10D60..0x10D98 (image base 0x8000): a random-delay scheduler
 * and a resource free/cleanup. Offline structural description only.
 *   0x10D30(_, arg): r = provider+56();                          // entropy
 *                    tail provider+368(arg, 0, r % 1000000);     // schedule with a random delay in [0, 1e6)
 *   0x10D60(): ptr = [0x2000BFDC];                               // cached object
 *              if (ptr) { provider+380(ptr[32]); provider+104(ptr); [0x2000BFDC] = 0; }  // notify, free, clear */
#include <stdint.h>

#define G_OBJ ((void * volatile *)0x2000BFDCu)

typedef struct {
    uint32_t (*prov56)(void);                                   /* provider +56 (entropy) */
    void (*prov368)(uint32_t a0, uint32_t a1, uint32_t delay);  /* provider +368 (schedule) */
    void (*prov380)(uint32_t a0);                               /* provider +380 */
    void (*free_104)(void *p);                                  /* provider +104 (free) */
} rsf_env_t;

/* 0x10D30 */
void rand_schedule_10d30(const rsf_env_t *e, uint32_t arg) {
    uint32_t r = e->prov56();
    e->prov368(arg, 0, r % 1000000u);   /* tail call */
}

/* 0x10D60 */
void free_cached_10d60(const rsf_env_t *e) {
    uint8_t *ptr = (uint8_t *)*G_OBJ;
    if (ptr == 0)
        return;
    uint16_t field = (uint16_t)(ptr[32] | (ptr[33] << 8));
    e->prov380(field);
    e->free_104(ptr);
    *G_OBJ = 0;
}
