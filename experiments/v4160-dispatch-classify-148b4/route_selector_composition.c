#include <stdint.h>
/* Diagnostic composition only. The after_header state is a boundary snapshot,
 * NOT the final CPU state. Only the selector's default path is followed.
 * Callbacks and memory accesses must return normally; s0/sp are assumed stable
 * across indirect calls. This interface is not the original firmware ABI. */
#ifdef __cplusplus
extern "C" {
#endif
struct tracked { uint32_t s0,s1,s2,sp,a0,a1; };
typedef uint8_t (*read_byte)(void *,uint32_t);
typedef uint16_t (*read_half)(void *,uint32_t);
typedef void (*write_half)(void *,uint32_t,uint16_t);
typedef uint32_t (*read_word)(void *,uint32_t);
typedef void (*direct_call)(void *,uint32_t,uint32_t,struct tracked *);
typedef void (*provider_call)(void *,uint32_t,uint32_t,uint32_t,uint32_t,
                              uint32_t,uint32_t *,uint32_t *);
uint32_t route_header(uint32_t,struct tracked *,read_byte,direct_call,void *);
uint32_t selector_provider(uint32_t,uint32_t,uint32_t,uint32_t,read_half,
                           write_half,read_word,provider_call,void *,uint32_t *);
__declspec(dllexport) uint32_t route_selector(uint32_t command,struct tracked *after_header,
    uint32_t cap,read_byte read8,read_half read16,write_half write16,read_word read32,
    direct_call direct,provider_call provider,void *ctx,uint32_t out[8])
{
    uint32_t pc; unsigned i;
    for (i=0;i<8;i++) out[i]=0;
    pc=route_header(command,after_header,read8,direct,ctx);
    if (pc!=0x14800u) return pc;
    return selector_provider(after_header->s0,after_header->sp,after_header->s2,
                             cap,read16,write16,read32,provider,ctx,out);
}
#ifdef __cplusplus
}
#endif
