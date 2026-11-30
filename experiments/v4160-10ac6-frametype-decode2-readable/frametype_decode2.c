/* Readable C for original v4.1.60 0x10AC6..0x10B08 and 0x10B0A..0x10B5E (image base 0x8000): two more frame-type to
 * action-code decoders (like 0x10870). Each tests packet bytes by bit priority and tail-calls 0x106C0 with the code.
 * Offline structural description only.
 *   0x10AC6(ptr): on ptr[3] (type) and ptr[4]:
 *       type&64 -> 83 ; ptr[4]&32 -> 84 ; type&0x80 -> 85 ; ptr[4]&16 -> 86 ; (type&16)==0 -> 82 ; else 87
 *   0x10B0A(ptr): [0x2000BFC4] = 1; then on ptr[4] and ptr[5]:
 *       ptr[4]&64 -> 87 ; ptr[5]&1 -> 86 ; ptr[5]&2 -> 84 ; (ptr[5]&4)==0 -> 82 ; ptr[4]&16 -> 83 ;
 *       (ptr[4]&32)==0 -> 82 ; else 85 */
#include <stdint.h>

#define FLAG_BFC4 ((volatile uint8_t *)0x2000BFC4u)

typedef struct { void (*forward_106c0)(uint32_t code); } fd_env_t;   /* 0x106C0 (tail) */

/* 0x10AC6 */
void frametype_decode_a_10ac6(const fd_env_t *e, const uint8_t *ptr) {
    uint8_t type = ptr[3], b4 = ptr[4];
    uint32_t code;
    if (type & 64)        code = 83;
    else if (b4 & 32)     code = 84;
    else if (type & 0x80) code = 85;
    else if (b4 & 16)     code = 86;
    else if ((type & 16) == 0) code = 82;
    else                  code = 87;
    e->forward_106c0(code);   /* tail */
}

/* 0x10B0A */
void frametype_decode_b_10b0a(const fd_env_t *e, const uint8_t *ptr) {
    *FLAG_BFC4 = 1;
    uint8_t b4 = ptr[4], b5 = ptr[5];
    uint32_t code;
    if (b4 & 64)          code = 87;
    else if (b5 & 1)      code = 86;
    else if (b5 & 2)      code = 84;
    else if ((b5 & 4) == 0) code = 82;
    else if (b4 & 16)     code = 83;
    else if ((b4 & 32) == 0) code = 82;
    else                  code = 85;
    e->forward_106c0(code);   /* tail */
}
