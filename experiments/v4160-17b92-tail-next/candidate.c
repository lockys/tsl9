/* Independent straight-line projection of the pinned sequence; see README. */
#include <stdint.h>

typedef struct State State;
typedef int (*Read)(void *, uint32_t, uint32_t, uint32_t *);
typedef int (*Write)(void *, uint32_t, uint32_t, uint32_t);
typedef int (*Provider)(void *, State *, uint32_t *, int *);
struct State {
    uint32_t r[32];
    uint32_t pc;
    void *ctx;
    Read read;
    Write write;
    Provider provider;
};

/* 0: stopped normally, 1: callback failed. has_dest=0 represents None. */
#ifdef __cplusplus
extern "C"
#endif
#ifdef _WIN32
__declspec(dllexport)
#endif
int candidate(State *s, uint32_t *dest, int *has_dest) {
    uint32_t v, target;
    int present;
    s->pc = 0x17b96;
    if (s->read(s->ctx, s->r[3] + 378u, 1, &v)) return 1;
    s->r[15] = v;
    s->pc = 0x17b98;
    if (v != 0) {
        s->pc = 0x17bc2;
        if (s->read(s->ctx, s->r[3] + 378u, 1, &v)) return 1;
        s->r[10] = v;
        *dest = s->r[1] & ~1u;
        s->pc = *dest;
        *has_dest = 1;
        return 0;
    }
    s->r[2] -= 16u;
    s->r[13] = 0;
    s->r[12] = 100;
    s->r[11] = 0;
    s->r[10] = 0x176a0;
    s->pc = 0x17bac;
    if (s->write(s->ctx, s->r[2] + 12u, s->r[1], 4)) return 1;
    s->pc = 0x17bb0;
    if (s->write(s->ctx, s->r[3] + 377u, 0, 1)) return 1;
    s->r[1] = 0x17bb4;
    s->pc = 0x17bb4;
    if (s->provider(s->ctx, s, &target, &present)) return 1;
    s->r[0] = 0;
    if (!present || target != 0x17bb4) {
        *has_dest = present;
        if (present) {
            s->pc = target;
            *dest = target;
        }
        return 0;
    }
    s->pc = 0x17bb6;
    if (s->read(s->ctx, s->r[2] + 12u, 4, &v)) return 1;
    s->r[1] = v;
    s->pc = 0x17bba;
    if (s->read(s->ctx, s->r[3] + 378u, 1, &v)) return 1;
    s->r[10] = v;
    s->r[2] += 16u;
    *dest = s->r[1] & ~1u;
    *has_dest = 1;
    s->pc = *dest;
    return 0;
}
