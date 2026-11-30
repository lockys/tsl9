/* Readable C for original v4.1.60 functions 0x92BA and 0x92F2 (image base 0x8000).
 * Device-identity helpers over the chip factory-information page at 0x1FFFF7E8 / 0x1FFFF7EC.
 * Offline structural description only.
 *
 *   0x92BA(dst): assemble a 14-byte device id:
 *     copy(dst,     0x1FFFF7EC, 8);     // first 8 bytes
 *     copy(dst + 8, 0x1FFFF7E8, 6);     // next 6 bytes  (tail call)
 *
 *   0x92F2(ptr, len): if (len != 14) return 1;
 *                     build the local 14-byte id and compare to ptr[0..13];
 *                     return 0 if identical, 1 otherwise.
 */
#include <stdint.h>

#define FACTORY_A ((const void *)0x1FFFF7ECu)
#define FACTORY_B ((const void *)0x1FFFF7E8u)

typedef struct {
    void (*copy_76)(void *dst, const void *src, uint32_t len);   /* provider +76 */
} devid_env_t;

void device_id_build_92ba(const devid_env_t *e, uint8_t *dst) {
    e->copy_76(dst, FACTORY_A, 8);
    e->copy_76(dst + 8, FACTORY_B, 6);
}

uint32_t device_id_match_92f2(const devid_env_t *e, const uint8_t *ptr, uint32_t len) {
    if (len != 14u) {
        return 1;
    }
    uint8_t local[14];
    device_id_build_92ba(e, local);
    for (uint32_t i = 0; i < 14u; i++) {
        if (ptr[i] != local[i]) {
            return 1;
        }
    }
    return 0;
}
