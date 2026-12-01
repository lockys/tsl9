/* Readable C for original v4.1.60 functions 0x94EE and 0x9508 (image base 0x8000).
 * Offline structural description only.
 *
 * 0x94EE records three config fields into the block at 0x2000BEBC and then tail-jumps to the
 * continuation pointer passed in a0 (with a0 cleared to 0). 0x9508 allocates a parameter table
 * via 0x9410, stores the pointer at 0x2000BECC, fills seven halfword entries, and tail-calls
 * the post-init hook 0x93AA.
 *
 *   0x9410(size) : allocator (returns a buffer pointer or 0)
 *   0x93AA()     : post-init hook (tail)
 *
 *   0x94EE(cont, a1, a2):
 *     *(uint8_t  *)0x2000BEC0 = 1;       // [block+4]
 *     *(uint16_t *)0x2000BEC4 = a2;      // [block+8]
 *     *(uint32_t *)0x2000BEC8 = a1;      // [block+12]
 *     a0 = 0; tail (*cont)();            // jr to the passed continuation
 *
 *   0x9508():
 *     p = alloc_9410(3);
 *     *(void**)0x2000BECC = p;
 *     if (!p) return;
 *     p[0]=435; p[6]=435; p[2]=80; p[4]=80; p[8]=130; p[10]=0; p[12]=0;  // halfwords
 *     tail 0x93AA();
 */
#include <stdint.h>

#define CFG_B4   (*(volatile uint8_t  *)0x2000BEC0u)
#define CFG_B8   (*(volatile uint16_t *)0x2000BEC4u)
#define CFG_B12  (*(volatile uint32_t *)0x2000BEC8u)
#define PARAM_PTR (*(volatile uint32_t *)0x2000BECCu)

typedef void (*cont_fn)(void);
extern uint16_t *alloc_9410(uint32_t size);
extern void      hook_93aa(void);

uint32_t config_set_94ee(cont_fn cont, uint32_t a1, uint32_t a2) {
    CFG_B4  = 1u;
    CFG_B8  = (uint16_t)a2;
    CFG_B12 = a1;
    cont();          /* original: a0 = 0; jr cont */
    return 0;
}

void param_table_init_9508(void) {
    uint16_t *p = alloc_9410(3);
    PARAM_PTR = (uint32_t)p;
    if (!p) return;
    p[0] = 435; p[3] = 435;   /* byte offsets 0 and 6 */
    p[1] = 80;  p[2] = 80;    /* offsets 2 and 4 */
    p[4] = 130; p[5] = 0; p[6] = 0;  /* offsets 8,10,12 */
    hook_93aa();
}
