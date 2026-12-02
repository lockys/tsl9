/* Offline projection, not firmware code. All arithmetic is RV32 modulo 2^32.
 * Callbacks may change x1..x31 and memory, but must preserve x0=0.
 * A nonzero call result means the specified continuation was reached, not
 * necessarily that a real callee returned. Zero stops without an epilogue. */
#include <stdint.h>

typedef struct Machine Machine;
struct Machine {
    uint32_t r[32], pc;
    void *context;
    /* Return nonzero only for a successful, complete 32-bit access. */
    int (*load32)(Machine *, uint32_t address, uint32_t *value);
    int (*store32)(Machine *, uint32_t address, uint32_t value);
    /* Called at the external target after ra and pc are updated. */
    int (*call)(Machine *, unsigned which);
};

enum { RA = 1, SP = 2, A0 = 10, A1 = 11, A2 = 12, A5 = 15 };
enum { DONE = 0, INVALID_READ = 1, INVALID_WRITE = 2, NO_RETURN = 3, INVALID_X0 = 4 };

int writer_13052(Machine *m)
{
    uint32_t value;
    int ok;
    if (m->r[0]) return INVALID_X0;
    m->r[A5] = 0x40000u;
    ok = m->load32(m, m->r[A5] + 76u, &value);
    if (m->r[0]) return INVALID_X0;
    if (!ok) return INVALID_READ;
    m->r[A5] = value;
    m->r[SP] -= 272u;
    ok = m->store32(m, m->r[SP] + 268u, m->r[RA]);
    if (m->r[0]) return INVALID_X0;
    if (!ok) return INVALID_WRITE;
    m->r[A0] = m->r[SP];
    m->r[A2] = 256u;
    m->r[A1] = 0x2000c694u;
    m->r[RA] = 0x1306eu;
    m->pc = m->r[A5] & ~1u;
    ok = m->call(m, 0);
    if (m->r[0]) return INVALID_X0;
    if (!ok) return NO_RETURN;
    m->pc = 0x1306eu;
    m->r[A0] = 0x08077000u;
    m->r[A1] = m->r[SP];
    m->r[A0] += 1536u;
    m->r[RA] = 0x1307cu;
    m->pc = 0x9c0au;
    ok = m->call(m, 1);
    if (m->r[0]) return INVALID_X0;
    if (!ok) return NO_RETURN;
    m->pc = 0x1307cu;
    ok = m->load32(m, m->r[SP] + 268u, &value);
    if (m->r[0]) return INVALID_X0;
    if (!ok) return INVALID_READ;
    m->r[RA] = value;
    m->r[SP] += 272u;
    m->pc = m->r[RA] & ~1u;
    return DONE;
}
