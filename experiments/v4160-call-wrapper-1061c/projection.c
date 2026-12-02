#include <stdint.h>
/* Host event projection, not firmware ABI. Stops before the tail target. */
#ifdef __cplusplus
extern "C" {
#endif
typedef void (*write_byte)(void *,uint32_t,uint8_t);
struct result { uint32_t pc,sp,ra,a0,a1,a2; };
__declspec(dllexport) void wrapper_1061c(uint32_t sp,uint32_t ra,uint32_t a0,
    uint32_t a1,uint32_t a2,write_byte write,void *ctx,struct result *out)
{
    (void)a0;
    write(ctx,0x2000bfb8u,0u);
    out->pc=0x90b0u; out->sp=sp; out->ra=ra;
    out->a0=0x1061cu; out->a1=a1; out->a2=a2;
}
#ifdef __cplusplus
}
#endif
