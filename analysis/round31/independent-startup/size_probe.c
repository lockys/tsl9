#include <stdint.h>
#include "gatt_runtime.h"
#ifdef __cplusplus
extern "C" {
#endif
extern const uint32_t startup_sizes[19];
__attribute__((used)) const uint32_t startup_sizes[19]={
 sizeof(void*),sizeof(da_machine),sizeof(rp_machine),sizeof(bt_machine),
 sizeof(dr_machine),sizeof(rtb_machine),sizeof(bl_machine),sizeof(br_machine),
 sizeof(gp_machine),sizeof(gr_machine),sizeof(da_backend),sizeof(rp_backend),
 sizeof(bt_backend),sizeof(bl_backend),sizeof(gr_backend),
 sizeof(rp_storage),sizeof(bl_storage),
 2u*(RP_SCRATCH_BYTES+RP_DEPENDENCY_BYTES),2u*sizeof(uint8_t)+2u*sizeof(uint16_t)
};
#ifdef __cplusplus
}
#endif
