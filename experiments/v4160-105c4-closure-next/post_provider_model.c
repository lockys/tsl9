/* Synthetic continuation only. All addresses are RV32 integers, never host pointers.
 * The callback must perform one complete little-endian access or fail without
 * modifying memory. It records successful accesses in order, including reads. */
#include <stdint.h>
typedef int (*post_access)(void *, uint32_t, int, uint32_t, unsigned, uint32_t *);

/* Returns 0 at a jalr boundary, -1 on unsupported input/access. pc and target
 * describe the unexecuted jalr; registers retain the pre-jalr values. */
int post_provider_model(uint32_t call, uint32_t r[32], void *ctx,
                        post_access access, uint32_t *pc, uint32_t *target) {
    uint32_t v, a;
    if (!r || !access || !pc || !target || r[0] || (call != 0x91b4u && call != 0x922eu)) return -1;
#define READ(P,A,W,D) do { a=(A); if ((a & ((W)-1u)) || access(ctx,(P),0,a,(W),&v)) return -1; (D)=v; } while (0)
#define WRITE(P,A,W,V) do { a=(A); v=(V); if ((a & ((W)-1u)) || access(ctx,(P),1,a,(W),&v)) return -1; } while (0)
    if (call == 0x91b4u) {
        r[15]=12u; r[15]=r[9]*r[15]; r[11]=1u;
        READ(0x91beu,r[3]+166u,1u,r[10]);
        r[11] <<= (r[9]&31u); r[15] += r[18];
        WRITE(0x91c8u,r[15],1u,r[8]&255u);
        WRITE(0x91ccu,r[15]+8u,4u,r[20]);
        r[15]=1000u; r[12]=r[19]*r[15]; r[11]<<=16;
        r[15]=625u; r[11]>>=16; r[12]/=r[15]; r[15]=0x40000u;
        if (!r[8]) {
            READ(0x922cu,r[15]+88u,4u,r[15]);
            *pc=0x922eu; *target=r[15]&~1u; return 0;
        }
        READ(0x91eau,r[2]+24u,4u,r[8]);
        READ(0x91ecu,r[2]+28u,4u,r[1]);
        READ(0x91eeu,r[2]+20u,4u,r[9]);
        READ(0x91f0u,r[2]+16u,4u,r[18]);
        READ(0x91f2u,r[2]+12u,4u,r[19]);
        READ(0x91f4u,r[2]+8u,4u,r[20]);
        READ(0x91f6u,r[15]+556u,4u,r[6]);
        r[2]+=32u; *pc=0x91fcu; *target=r[6]&~1u; return 0;
    }
    r[10]=(r[10]==0u);
    READ(0x9234u,r[2]+28u,4u,r[1]);
    READ(0x9236u,r[2]+24u,4u,r[8]);
    READ(0x9238u,r[2]+20u,4u,r[9]);
    READ(0x923au,r[2]+16u,4u,r[18]);
    READ(0x923cu,r[2]+12u,4u,r[19]);
    READ(0x923eu,r[2]+8u,4u,r[20]);
    r[2]+=32u; *pc=0x9242u; *target=r[1]&~1u; return 0;
#undef READ
#undef WRITE
}
