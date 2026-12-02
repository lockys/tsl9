/* Offline behavioral model, not a firmware ABI. All addresses wrap at 32 bits. */
#include <stdint.h>

typedef uint32_t (*read_fn)(void *, uint32_t, unsigned);
typedef void (*write_fn)(void *, uint32_t, unsigned, uint32_t);
typedef void (*call_fn)(void *, uint32_t, uint32_t, uint32_t);
typedef struct { void *ctx; read_fn read; write_fn write; call_fn call; } full_ops;

#ifdef __cplusplus
extern "C"
#endif
__declspec(dllexport) void full_candidate(uint32_t event, uint32_t gp, uint32_t sp,
                                         const full_ops *o)
{
    static const unsigned regs[] = {8, 9, 18, 19, 1, 20, 21};
    static const unsigned offsets[] = {24, 20, 16, 12, 28, 8, 4};
    static const unsigned restore[] = {28, 24, 20, 16, 12, 8, 4};
    unsigned i, t;
    uint32_t frame = sp - 32u;
    for (i = 0; i != 7; ++i)
        o->write(o->ctx, frame + offsets[i], 4, 0x12340000u + regs[i]);
    for (i = 0; i < 254; i += 2) {
        uint32_t base = o->read(o->ctx, gp + 96u, 4);
        uint32_t key = o->read(o->ctx, base + i, 1);
        if (key == event) {
            uint32_t value = o->read(o->ctx, base + i + 1u, 1);
            o->call(o->ctx, 0x155d0u, value, 0);
        }
    }
    for (i = 1; i != 36; ++i) {
        for (t = 0; t != 2; ++t) {
            uint32_t base = o->read(o->ctx, gp + 100u + 4u*t, 4);
            uint32_t low = o->read(o->ctx, base + i*7u, 1);
            uint32_t high = o->read(o->ctx, base + i*7u + 1u, 1);
            uint32_t key = low | ((high & 1u) << 8);
            if (key == event && (high & 2u))
                o->call(o->ctx, 0x1798au, t, i);
        }
    }
    for (i = 0; i != 7; ++i) (void)o->read(o->ctx, frame + restore[i], 4);
}
