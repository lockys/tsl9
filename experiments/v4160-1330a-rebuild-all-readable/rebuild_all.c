/* Readable C for original v4.1.60 0x1330A..0x1333A (image base 0x8000): unconditionally rebuilds all six preset
 * blocks (each builder also re-transmits its block), then tail-calls provider slot +360 (configure) with
 * (0x410, 0, 0). This is the forced-reset counterpart to the conditional restore at 0x131C2. Offline structural
 * description only. */
#include <stdint.h>

typedef struct {
    void (*preset6_init)(void);   /* 0x1316A */
    void (*preset_init)(void);    /* 0x12E86 */
    void (*preset2_init)(void);   /* 0x12F18 */
    void (*preset3_init)(void);   /* 0x12F7A */
    void (*preset4_init)(void);   /* 0x13084 */
    void (*preset5_init)(void);   /* 0x13108 */
    void (*configure)(uint32_t a0, uint32_t a1, uint32_t a2);   /* provider +360 */
} ra_env_t;

void rebuild_all_presets(const ra_env_t *e) {
    e->preset6_init();
    e->preset_init();
    e->preset2_init();
    e->preset3_init();
    e->preset4_init();
    e->preset5_init();
    e->configure(0x410u, 0u, 0u);   /* 1040 = 0x410 */
}
