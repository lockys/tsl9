/* Readable C for original v4.1.60 0x12AD0..0x12B22 (image base 0x8000): an opcode dispatcher that emits a canned
 * response for two opcodes. Offline structural description only.
 *   op == 0: 0x1299E();                                        // handler for opcode 0
 *   op == 1: 0x19BF0(buf, &0x19D08, 94);  0x128FE(buf, 94);    // copy the 94-byte canned response and send it
 *   op == 2: 0x19BF0(buf, &0x19D68, 106); 0x128FE(buf, 106);   // copy the 106-byte canned response and send it
 *   else   : (nothing)
 * The response source addresses 0x19D08 / 0x19D68 are PC-relative; 0x19BF0 copies, 0x128FE sends. */
#include <stdint.h>

#define RESP1 ((const void *)0x19D08u)   /* 94-byte canned response */
#define RESP2 ((const void *)0x19D68u)   /* 106-byte canned response */

typedef struct {
    void (*c1299e)(void);                                     /* 0x1299E */
    void (*copy_19bf0)(void *dst, const void *src, uint32_t n);/* 0x19BF0 */
    void (*send_128fe)(const void *buf, uint32_t len);        /* 0x128FE */
} od_env_t;

void opcode_dispatch_12ad0(const od_env_t *e, uint32_t op) {
    uint8_t buf[124];
    switch (op) {
        case 0:
            e->c1299e();
            break;
        case 1:
            e->copy_19bf0(buf, RESP1, 94);
            e->send_128fe(buf, 94);
            break;
        case 2:
            e->copy_19bf0(buf, RESP2, 106);
            e->send_128fe(buf, 106);
            break;
        default:
            break;
    }
}
