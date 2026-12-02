/* Offline bounded model. Callback operations are atomic on failure. */
#include <stdint.h>
typedef int (*dealloc_access)(void *, int, uint32_t, unsigned, uint32_t *);
int reference_deallocate_model(uint32_t r[32], void *ctx, dealloc_access access,
                               uint32_t *stop) {
    uint32_t v;
#define STORE(a, x) do { v=(x); if(access(ctx,1,(a),4,&v)) return -1; } while(0)
#define LOAD(a, n, dst) do { if(access(ctx,0,(a),(n),&v)) return -1; (dst)=v; } while(0)
    r[2] -= 16u;
    STORE(r[2]+8u, r[8]);
    STORE(r[2]+4u, r[9]);
    r[8] = 0x40024000u;
    STORE(r[2]+12u, r[1]);
    LOAD(r[8]+0x20cu, 4, r[9]);
    STORE(r[8]+0x20cu, 0);
    if (access(ctx,2,0,0,&v)) return -1; /* fence.i */
    if (r[10] != 0) {
        LOAD(r[10]-2u, 1, r[14]);
        r[15] = 255;
        if (r[14] == r[15]) {
            r[1] = 0x200001f8u;
            *stop = 0x431fcu;
            return 0;
        }
        STORE(r[8]+0x20cu, r[9]);
        r[10] = 4;
    } else {
        STORE(r[8]+0x20cu, r[9]);
        r[10] = 5;
    }
    LOAD(r[2]+12u, 4, r[1]);
    LOAD(r[2]+8u, 4, r[8]);
    LOAD(r[2]+4u, 4, r[9]);
    r[2] += 16u;
    *stop = 0x431e2u;
    return 0;
#undef STORE
#undef LOAD
}
