#ifndef TSL9_STARTUP_CLOCK_H
#define TSL9_STARTUP_CLOCK_H
#include "dnd_actions.h"
#define SC_API_VERSION 1
#define SC_CONTROL UINT32_C(0x40021000)
#define SC_CONFIG UINT32_C(0x40021004)
#define SC_INTERRUPT UINT32_C(0x40021008)
#ifdef __cplusplus
extern "C" {
#endif
typedef struct {
 void *context;
 da_flow (*read)(void *,uint32_t,unsigned,uint32_t,uint32_t,da_scalar *);
 da_flow (*write)(void *,uint32_t,uint32_t,unsigned,uint32_t,uint32_t);
} sc_backend;
typedef struct {
 const sc_backend *io;da_flow flow;
 uint32_t boundary_va,boundary_address,needed_mask,reads,writes,hse_iterations;
} sc_machine;
/* Complete fixed Runtime1849E..18588 SystemInit, no ROM calls or heap.
   Register names are conveniences; addresses/masks/order follow original bytes.
   Local loop/status objects have no fake target stack address. Every MMIO read
   is fresh. The first loop stops on bit17 or4096 iterations, then re-reads bit17.
   PLL and switch waits have no native timeout. Bound host providers explicitly
   to stop unready synthetic streams; never add an invented native return.
   RETURNED means this component returned, not proof of measured clock speed.
   Backend and machine stable/non-reentrant; TRANSFER sticky. */
void sc_init(sc_machine *,const sc_backend *);
da_flow sc_run(sc_machine *);
#if defined(__riscv) && __riscv_xlen == 32
/* Actual RV32-only volatile MMIO path, compiled but never host-executed.
   Literal fixed-target accesses; no claim of exact board/resident-ROM match. */
void sc_native_init(void);
#endif
#ifdef __cplusplus
}
#endif
#endif
