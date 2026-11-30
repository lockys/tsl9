/* Readable C for original v4.1.60 0x12D92..0x12E4A (image base 0x8000): initialises the RX/TX subsystem. It clears the
 * 32-slot table (0x2000C038) and a second region (0x2000C1B8), programs two hardware windows via 0x9A24, builds a
 * 32-byte config (with an id-dependent divisor from GP+108), applies it with 0x18AB0, and enables the sink interrupt
 * bit at 0x40006414. Offline structural description only. */
#include <stdint.h>

typedef struct {
    void (*fill_72)(void *dst, uint32_t v, uint32_t n);                     /* +72 */
    void (*hw_9a24)(uint32_t a0, uint32_t a1, uint32_t a2);                 /* 0x9A24 */
    void (*memset_8520)(void *dst, uint32_t v, uint32_t n);                 /* 0x8520 */
    void (*apply_18ab0)(uint32_t hw, const void *cfg);                     /* 0x18AB0 */
} ri_env_t;

#define SLOT_TABLE 0x2000C038u
#define REGION2    0x2000C1B8u
#define HW_WIN     0x40010800u
#define SINK       0x40006400u

/* `dev_id` = *(GP+108); `sink_en` points at the 32-bit register 0x40006414. */
void rxtx_init(const ri_env_t *e, uint32_t dev_id, volatile uint32_t *sink_en) {
    uint8_t cfg[32];

    e->fill_72((void *)SLOT_TABLE, 0, 384);
    e->fill_72((void *)REGION2, 0, 228);
    e->hw_9a24(HW_WIN, 0x1000, 24);
    e->hw_9a24(HW_WIN, 0x0800, 72);

    e->memset_8520(cfg, 0, 32);
    *(uint32_t *)(cfg + 12) = 1;
    *(uint16_t *)(cfg + 4) = 1029;
    {
        uint16_t divisor = (dev_id == 0x7270E00u) ? 10u
                         : (dev_id == 0x8954400u) ? 12u
                         : (dev_id == 0x5B8D800u) ? 8u : 0u;
        *(uint16_t *)(cfg + 0) = divisor;
    }
    e->apply_18ab0(SINK, cfg);
    *sink_en |= 2u;
}
