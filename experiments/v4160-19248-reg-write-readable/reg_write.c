/* Readable C for original v4.1.60 0x19248..0x1926E (image base 0x8000): writes a value split across two MMIO
 * registers. It calls 0x1919C(), writes (val >> 16) & 15 to the halfword at 0x40002808 and val & 0xFFFF to the
 * halfword at 0x4000280C, then tail-calls 0x191AE(). Offline structural description only (neutral register write). */
#include <stdint.h>

#define REG_HI ((volatile uint16_t *)0x40002808u)
#define REG_LO ((volatile uint16_t *)0x4000280Cu)

typedef struct {
    void (*pre_1919c)(void);    /* 0x1919C */
    void (*post_191ae)(void);   /* 0x191AE (tail) */
} rw_env_t;

void reg_write_19248(const rw_env_t *e, uint32_t val) {
    e->pre_1919c();
    *REG_HI = (uint16_t)((val >> 16) & 15);
    *REG_LO = (uint16_t)(val & 0xFFFF);
    e->post_191ae();
}
