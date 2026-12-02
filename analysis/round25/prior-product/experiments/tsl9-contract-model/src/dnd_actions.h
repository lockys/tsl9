#ifndef TSL9_DND_ACTIONS_H
#define TSL9_DND_ACTIONS_H
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif
/* Freestanding fixed-input logic. No target RAM object, heap, MMIO, clock,
   startup, ROM implementation or transport. The backend owns those contracts. */
typedef enum { DA_RETURNED,DA_HALT,DA_TRANSFER } da_flow;
typedef enum { DA_ROM,DA_NATIVE } da_kind;
typedef struct {uint32_t value,known;} da_scalar;
typedef struct {
 void *context;
 da_flow (*read)(void *,uint32_t,unsigned,uint32_t,uint32_t,uint32_t *);
 da_flow (*write)(void *,uint32_t,uint32_t,unsigned,uint32_t);
 da_flow (*call)(void *,da_kind,uint32_t,uint32_t,const uint32_t *,unsigned,da_scalar *);
 da_flow (*schedule)(void *,uint32_t,uint32_t,uint32_t);
} da_backend;
typedef struct {
 da_backend io;da_flow flow;uint32_t boundary_va,boundary_address;
} da_machine;
void da_init(da_machine *,const da_backend *);
int da_recognizes(uint32_t);
/* Only81DE defines a query scalar. Other entries retain unknown return data.
   Provider failures preserve the preceding state; TRANSFER is sticky. */
da_flow da_run(da_machine *,uint32_t,uint32_t,da_scalar *);
#ifdef __cplusplus
}
#endif
#endif
