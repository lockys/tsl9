/* Readable C for original v4.1.60 0x12B24.. (image base 0x8000): an effect/mode selector for the 14-entry output
 * system. It resets (0x1070A), clears (0x129C4) and runs mode_clear(1)/mode_clear(2) first, then dispatches mode 0..6
 * through the ROM jump table at 0x1A680 to build a small preset entry. Offline structural description only. */
#include <stdint.h>

typedef struct {
    void (*reset_1070a)(void);                                /* 0x1070A */
    void (*clear_14)(void);                                   /* 0x129C4 */
    void (*mode_clear)(uint32_t flag);                        /* 0x12AA0 */
    void (*preset_load_process)(void);                        /* 0x1299E */
    void (*h16dd4)(uint32_t a0);                              /* 0x16DD4 */
    void (*entry_builder)(const void *buf, uint32_t len);     /* 0x128FE */
} es_env_t;

/* `cfg` points at the GP+112 config region; cfg[0..3]/cfg[4..5] feed modes 4 and 5 (cfg+8.. for mode 5). */
void effect_select(const es_env_t *e, uint32_t mode, const uint8_t *cfg) {
    e->reset_1070a();
    e->clear_14();
    e->mode_clear(1);
    e->mode_clear(2);
    if (mode > 6) return;

    switch (mode) {
    case 0: {
        uint32_t v = (0x3E90u << 12) + 820u;
        e->entry_builder(&v, 4);
        break;
    }
    case 1:
        e->preset_load_process();
        e->h16dd4(1);
        e->h16dd4(2);
        break;
    case 2:
    case 3: {
        uint32_t v = (0x21C0u << 12) + 169u;
        e->entry_builder(&v, 4);
        break;
    }
    case 4: {
        uint8_t buf[6];
        buf[0] = cfg[0]; buf[1] = cfg[1]; buf[2] = cfg[2]; buf[3] = cfg[3];
        buf[4] = cfg[4]; buf[5] = cfg[5];
        e->entry_builder(buf, 6);
        break;
    }
    case 5: {
        uint8_t buf[6];
        buf[0] = cfg[8]; buf[1] = cfg[9]; buf[2] = cfg[10]; buf[3] = cfg[11];
        buf[4] = cfg[12]; buf[5] = cfg[13];
        e->entry_builder(buf, 6);
        break;
    }
    case 6: {
        uint32_t v = (0x4980u << 12) + 169u;
        e->entry_builder(&v, 4);
        break;
    }
    default:
        break;
    }
}
