/* Readable C for original v4.1.60 0x09410..0x09452 (image base 0x8000): the config-table allocator used by 0x09454 /
 * 0x09508 / 0x0954E. It frees any previously-allocated config, resets the bookkeeping globals, and allocates a fresh
 * block of `count` 6-byte entries. Offline structural description only.
 *   old = [0x2000BECC];
 *   if (old != 0) { provider+104(old); [0x2000BECC] = 0; [0x2000BEC8] = 0; 0x93EE(); }   // free previous + cleanup
 *   return provider+112(count * 6);                                                       // allocate count*6 bytes (tail) */
#include <stdint.h>
#include <stddef.h>

#define G_CFG ((void * volatile *)0x2000BECCu)
#define G_AUX ((volatile uint32_t *)0x2000BEC8u)

typedef struct {
    void (*free_104)(void *p);        /* provider +104 */
    void (*cleanup_93ee)(void);       /* 0x93EE */
    void *(*alloc_112)(uint32_t n);   /* provider +112 (tail) */
} cm_env_t;

void *config_alloc_09410(const cm_env_t *e, uint32_t count) {
    void *old = *G_CFG;
    if (old != 0) {
        e->free_104(old);
        *G_CFG = 0;
        *G_AUX = 0;
        e->cleanup_93ee();
    }
    return e->alloc_112(count * 6u);   /* tail call */
}
