#include <stdint.h>

#if defined(_WIN32)
#define EXPORT __declspec(dllexport)
#else
#define EXPORT
#endif
#ifdef __cplusplus
extern "C" {
#endif

typedef uint32_t (*read_fn)(void *, uint32_t, uint32_t);
typedef void (*write_fn)(void *, uint32_t, uint32_t, uint32_t);
typedef uint32_t (*status_fn)(void *, uint32_t);
uint32_t select_bank(uint32_t, status_fn, void *);
void next_fragment(uint32_t, uint32_t, uint32_t, read_fn, write_fn, void *, uint32_t *);
void branch_model(uint32_t *, read_fn, void *);
void tail_model(uint32_t, uint32_t, uint32_t, read_fn, write_fn, void *, uint32_t *);
void pack_model(uint32_t, uint32_t, uint32_t, read_fn, write_fn, void *, uint32_t *);

typedef struct { read_fn read; void *ctx; } status_context;
static uint32_t status_read(void *opaque, uint32_t address) {
    status_context *s = (status_context *)opaque;
    return s->read(s->ctx, address, 4);
}

/* out: a0,a1,a2,a3,a4,a5,a6. On early exit only out[0] is written. */
EXPORT void composed_model(uint32_t base, uint32_t source, uint32_t a6,
                           read_fn read, write_fn write, void *ctx, uint32_t *out) {
    status_context status = { read, ctx };
    uint32_t bank = select_bank(base, status_read, &status);
    uint32_t next[4], regs[6], tail[2], pack[3];
    if (bank == 4) { out[0] = 4; return; }
    next_fragment(base, source, bank, read, write, ctx, next);
    regs[0] = next[3]; regs[1] = source; regs[2] = next[2];
    regs[3] = next[1]; regs[4] = next[0]; regs[5] = a6;
    branch_model(regs, read, ctx);
    tail_model(regs[1], regs[4], regs[3], read, write, ctx, tail);
    pack_model(regs[1], regs[4], bank, read, write, ctx, pack);
    out[0] = pack[0]; out[1] = regs[1]; out[2] = pack[1];
    out[3] = bank; out[4] = pack[2]; out[5] = regs[4]; out[6] = regs[5];
}
#ifdef __cplusplus
}
#endif
