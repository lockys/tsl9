/* Readable C for original v4.1.60 functions 0xC776, 0xC798 and 0xC462 (image base 0x8000).
 * Offline structural description only.
 *
 * 0xC776 and 0xC798 dispatch through the provider function table at 0x40000 (write slot +76,
 * read slot +72), passing the gp+220 handle buffer and a count of 7. 0xC462 is a leaf equality
 * getter over [0x2000BF18].
 *
 *   provider[+72](handle, 0, 7)       : read entry
 *   provider[+76](handle, value, 7)   : write entry
 *   0xC6A8(p)                         : post-write continuation (tail)
 *
 *   0xC776(value):
 *     provider_write(gp+220, value, 7);
 *     tail 0xC6A8((void*)0x2000C290);
 *
 *   0xC798():
 *     tail provider_read(gp+220, 0, 7);
 *
 *   0xC462(): return ([0x2000BF18] == 1);
 */
#include <stdint.h>

typedef uint32_t (*provfn3)(void *handle, uint32_t a1, uint32_t a2);

#define PROV_SLOT72 (*(provfn3 *)0x40048u)   /* 0x40000 + 72 : read entry  */
#define PROV_SLOT76 (*(provfn3 *)0x4004Cu)   /* 0x40000 + 76 : write entry */

extern uint8_t  g_gp220;     /* gp+220 handle buffer base */
extern uint8_t  g_bf18;      /* [0x2000BF18] */
extern uint32_t post_c6a8(void *p);

uint32_t prov_write_c776(uint32_t value) {
    PROV_SLOT76(&g_gp220, value, 7u);
    return post_c6a8((void *)0x2000C290u);
}

uint32_t prov_read_c798(void) {
    return PROV_SLOT72(&g_gp220, 0u, 7u);
}

uint32_t get_bf18_eq1_c462(void) {
    return g_bf18 == 1u;
}
