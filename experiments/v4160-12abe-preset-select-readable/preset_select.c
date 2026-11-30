/* Readable C for original v4.1.60 0x12ABE and 0x12AD0 (image base 0x8000): two selectors over the 14-entry output
 * builder (0x128FE). 0x12ABE routes between a caller-supplied buffer and an alternate handler; 0x12AD0 picks one of
 * three built-in presets by mode. Offline structural description only. */
#include <stdint.h>

typedef struct {
    void (*entry_builder)(const void *buf, uint32_t len);          /* 0x128FE */
    void (*handler_16cc4)(uint32_t a0, uint32_t a1, uint32_t a2, uint32_t a3); /* 0x16CC4 */
    void (*preset_load_process)(void);                            /* 0x1299E (ROM 0x19CA8, 96 bytes) */
    void (*load_19bf0)(void *dst, const void *src, uint32_t n);   /* 0x19BF0 */
} ps_env_t;

#define ROM_PRESET1 0x19D08u    /* 94 bytes */
#define ROM_PRESET2 0x19D68u    /* 106 bytes */

/* 0x12ABE: a0 != 0 -> alternate handler; a0 == 0 -> build entries from the caller's buffer (a1, a2). */
void output_select(const ps_env_t *e, uint32_t a0, uint32_t a1, uint32_t a2) {
    if (a0) {
        e->handler_16cc4(a0, a1, a2, 0);       /* tail call */
    } else {
        e->entry_builder((const void *)a1, a2);/* tail call */
    }
}

/* 0x12AD0: load a built-in preset by `mode` and run it through the entry builder. */
void preset_select(const ps_env_t *e, uint32_t mode) {
    uint8_t buf[112];
    switch (mode) {
    case 0:
        e->preset_load_process();
        break;
    case 1:
        e->load_19bf0(buf, (const void *)ROM_PRESET1, 94);
        e->entry_builder(buf, 94);
        break;
    case 2:
        e->load_19bf0(buf, (const void *)ROM_PRESET2, 106);
        e->entry_builder(buf, 106);
        break;
    default:
        break;
    }
}
