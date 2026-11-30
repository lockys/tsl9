/* Readable C for original v4.1.60 accessors/converters at 0x81AA / 0x81B0 / 0x81CA / 0x81EE / 0x81F8
 * (image base 0x8000). Offline structural description only.
 *
 *   0x81AA() : return (uint8)gp[167];
 *   0x81B0() : v = provider+124();  return (v * 10) >> 4;    // scaled reading (x10/16)
 *   0x81CA() : return 0x81B0() * 1000;                       // same, scaled to larger unit
 *   0x81EE() : return (uint8)[0x2000BED5];
 *   0x81F8() : return (uint8)[0x2000BEEA];
 */
#include <stdint.h>

extern uint8_t g_gp167;      /* gp[167] */
extern uint8_t g_stBED5;     /* [0x2000BED5] */
extern uint8_t g_stBEEA;     /* [0x2000BEEA] */

typedef struct {
    uint32_t (*read_124)(void);   /* provider +124 */
} accessor_env_t;

uint32_t get_gp167_81aa(void) {
    return g_gp167;
}

uint32_t scaled_reading_81b0(const accessor_env_t *e) {
    uint32_t v = e->read_124();
    return (v * 10u) >> 4;
}

uint32_t scaled_reading_x1000_81ca(const accessor_env_t *e) {
    return scaled_reading_81b0(e) * 1000u;
}

uint32_t get_bed5_81ee(void) {
    return g_stBED5;
}

uint32_t get_beea_81f8(void) {
    return g_stBEEA;
}
