/* Readable C model of original v4.1.60 trap code. Entry points are 0x8448 and 0x8498 (the linear listing is
 * misaligned by the 2-byte pads at 0x8446/0x8496; see resync.asm). CSR/RAM effects are explicit.
 * The 128-byte frame layout: [0]=saved mepc, [4]=ra, [8]=tp, [12]=t0, [16]=t1, [20]=t2, [24]=s0, [28]=s1,
 * [32]=a0..[60]=a7, [64]=s2..[100]=s11, [104]=t3..[116]=t6. gp/sp are not in the frame. */
#include <stdint.h>

typedef struct { uint32_t slot[32]; } frame_t;   /* slot[0]=mepc, slot[1]=ra, ..., slot[29]=t6 (indices as offset/4) */
typedef struct { uint32_t csr_0x804, mepc; uint32_t regs[29]; uint32_t sp; } cpu_t;

/* 0x8448..0x8496 (Ecall M/U vector target): CSR 0x804 |= 32; mepc = frame[0]; restore ra..t6; sp += 128; mret. */
void trap_restore_8448(cpu_t *cpu, const frame_t *f) {
    cpu->csr_0x804 |= 32u;
    cpu->mepc = f->slot[0];
    for (int i = 0; i < 29; i++) cpu->regs[i] = f->slot[1 + i];
    cpu->sp += 128u;
}

/* 0x8498..0x851E (LLE vector wrapper): save ra..t6 to the frame (slot 0 is NOT written), call the function
 * pointer stored at GP+384 (a0 = that pointer, a1 = GP+384), restore ra..t6 from the frame, sp += 128, mret. */
typedef void (*handler_fn)(void);
void trap_wrapper_8498(frame_t *f, const uint32_t regs_in[29], uint32_t *regs_out, handler_fn handler) {
    for (int i = 0; i < 29; i++) f->slot[1 + i] = regs_in[i];
    handler();
    for (int i = 0; i < 29; i++) regs_out[i] = f->slot[1 + i];
}
