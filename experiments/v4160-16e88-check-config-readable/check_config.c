/* Readable C for original v4.1.60 0x16E88..0x16EFE (image base 0x8000): checks 0x16E0C() and, if it is nonzero,
 * returns it immediately; otherwise runs a fixed I/O configuration sequence for `which` and returns 0. The sequence:
 * send_poll(which, 128) (0x169DC); io2(which, 42, 0), io2(which, 41, 144), io2(which, 40, 130) (0x16A30);
 * act(which, 0), act(which, 1) (0x16B50); io2(which, 44, 0), io2(which, 43, 3) (0x16A30). Offline structural
 * description only. */
#include <stdint.h>

typedef struct {
    uint32_t (*check_16e0c)(void);                              /* 0x16E0C */
    uint32_t (*send_poll_169dc)(uint32_t which, uint32_t want); /* 0x169DC */
    void (*io2_16a30)(uint32_t which, uint32_t a1, uint32_t a2);/* 0x16A30 */
    void (*act_16b50)(uint32_t which, uint32_t a1);            /* 0x16B50 */
} cf_env_t;

uint32_t check_config_16e88(const cf_env_t *e, uint32_t which) {
    uint32_t r = e->check_16e0c();
    if (r != 0)
        return r;

    e->send_poll_169dc(which, 128);
    e->io2_16a30(which, 42, 0);
    e->io2_16a30(which, 41, 144);
    e->io2_16a30(which, 40, 130);
    e->act_16b50(which, 0);
    e->act_16b50(which, 1);
    e->io2_16a30(which, 44, 0);
    e->io2_16a30(which, 43, 3);
    return 0;
}
