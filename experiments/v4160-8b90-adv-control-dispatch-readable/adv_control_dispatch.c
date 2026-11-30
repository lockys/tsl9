/* Readable C for original v4.1.60 function at 0x8B90..0x8C80 (image base 0x8000).
 * The advertising / scan-response control dispatcher. It starts (adds) or stops (removes) an
 * advertising or scan-response set, keyed by a 16-bit handle, tracking the two channel keys in
 * gp[150] (advertising) and gp[154] (scan-response) and the channel handle bytes in gp[148]/gp[152].
 * 0xFFFE marks a free channel slot. Offline structural description only.
 *
 * Channel block: &gp[148 + idx*4] -> { byte handle@0, uint16 key@2 }, idx 0 = adv, idx 1 = scanrsp.
 */
#include <stdint.h>

#define KEY_FREE 0xFFFEu

extern uint16_t g_key[];      /* gp[150], gp[154] at stride 4 -> g_key[idx*2] */
extern uint8_t  g_handle[];   /* gp[148], gp[152] at stride 4 -> g_handle[idx*4] */

typedef struct {
    uint8_t  pad0[2];
    uint8_t  kind;            /* +2 */
    uint8_t  pad3;
    uint16_t stop_key;        /* +4  (used by the stop path) */
    uint8_t  pad6[4];
    uint16_t start_key;       /* +10 (used by the start path) */
} adv_param_t;

typedef struct {
    void (*reject_380)(uint32_t key, const adv_param_t *p);          /* provider +380 */
    void (*open_80)(uint32_t handle, uint32_t mode);                 /* provider +80  */
    void (*program_216)(uint32_t key, const void *rec, uint32_t handle); /* provider +216 */
    void (*cmd_8b6e)(uint32_t flag);                                 /* 0x8B6E */
    void (*remove_13e0e)(uint32_t key, uint32_t arg);                /* 0x13E0E */
} adv_ctl_env_t;

/* gp[150 + idx*4] and gp[154...] both via g_key index idx*2 (uint16 stride 4) */
static uint16_t key_get(uint32_t idx) { return g_key[idx * 2]; }
static void     key_set(uint32_t idx, uint16_t v) { g_key[idx * 2] = v; }

void adv_control_dispatch_8b90(const adv_ctl_env_t *env, uint32_t op, const adv_param_t *p) {
    if (op < 2u || op > 4u) {
        return;
    }

    if (op == 2u || op == 3u) {                 /* stop / remove */
        if (p->kind != 6u) return;
        uint16_t key = p->stop_key;
        uint32_t idx;
        if (key_get(0) == key)      idx = 0;
        else if (key_get(1) == key) idx = 1;
        else return;
        key_set(idx, KEY_FREE);                 /* free the channel */
        env->cmd_8b6e(1);
        env->remove_13e0e(p->stop_key, 0);
        return;
    }

    /* op == 4 : start / add */
    if (p->kind != 5u) return;
    uint16_t key = p->start_key;
    uint32_t idx;
    if (key_get(0) == KEY_FREE)      idx = 0;
    else if (key_get(1) == KEY_FREE) idx = 1;
    else {
        env->reject_380(key, p);                /* no free channel */
        return;
    }

    uint8_t handle = g_handle[idx * 4];
    key_set(idx, key);
    env->open_80(handle, 4);

    uint16_t rec = 247;                          /* 0xF7 on the stack */
    env->program_216(key, &rec, handle);

    /* keep advertising on if a channel slot remains free afterwards */
    uint32_t t = (key_get(0) == KEY_FREE) ? 0u : ((key_get(1) == KEY_FREE) ? 1u : 2u);
    env->cmd_8b6e(t < 2u ? 1u : 0u);
}
