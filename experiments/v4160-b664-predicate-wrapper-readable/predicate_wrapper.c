/* Readable C for original v4.1.60 0x0B664..0x0B678 and 0x09792..0x0979C (image base 0x8000): a status predicate and a
 * parameter-table-alloc wrapper. Offline structural description only.
 *   0xB664()     : return (([0x2000C233] & 0x60) == 0x40);   // bit6 set and bit5 clear in a status byte
 *   0x9792(flag) : return 0x9454(flag != 0 ? 250 : 2);       // tail: allocate a param table of 250 or 2 entries */
#include <stdint.h>

uint32_t status_b6_set_b5_clear_0b664(void) {
    return (*(volatile uint8_t *)0x2000C233u & 0x60u) == 0x40u;
}

typedef struct { uint32_t (*alloc_9454)(uint32_t count); } pw_env_t;

uint32_t param_table_wrapper_09792(const pw_env_t *e, uint32_t flag) {
    return e->alloc_9454(flag != 0 ? 250 : 2);   /* tail */
}
