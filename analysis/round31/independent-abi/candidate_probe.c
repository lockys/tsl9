/* Compile-only ABI probe against the exact cached WCH V1.40 header.
   Synthetic callbacks deliberately do not implement GATT or touch ROM/RAM.
   Never install these tables or execute this object on target hardware. */
#include <stddef.h>
#include "../../hardware/wchble_rom.h"
#ifdef __cplusplus
#define ASSERT static_assert
#define SAME(A,B) __is_same(A,B)
#define ALIGN(A) alignof(A)
extern "C" {
#else
#define ASSERT _Static_assert
#define SAME(A,B) __builtin_types_compatible_p(A,B)
#define ALIGN(A) _Alignof(A)
#endif
typedef bStatus_t (*reg_fn)(gattAttribute_t*,uint16_t,uint8_t,gattServiceCBs_t*);
typedef bStatus_t (*ccc_fn)(uint16_t,gattAttribute_t*,uint8_t*,uint16_t,uint16_t,uint16_t);
typedef bStatus_t (*role_fn)(uint8_t,gapBondCBs_t*,gapRolesCBs_t*);
typedef uint8_t (*write_fn)(uint16_t,gattAttribute_t*,uint8_t*,uint16_t,uint16_t,uint8_t);
typedef void (*state_fn)(uint32_t,gapRoleEvent_t*);
typedef void (*param_fn)(uint16_t,uint16_t,uint16_t,uint16_t);
ASSERT(SAME(__typeof__(GATTServApp_RegisterService),reg_fn),"register type");
ASSERT(SAME(__typeof__(GATTServApp_ProcessCCCWriteReq),ccc_fn),"CCCD type");
ASSERT(SAME(__typeof__(GAPRole_PeripheralStartDevice),role_fn),"role type");
ASSERT(SAME(pfnGATTWriteAttrCB_t,write_fn),"write callback type");
ASSERT(SAME(gapRolesStateNotify_t,state_fn),"state callback type");
ASSERT(SAME(gapRolesParamUpdateCB_t,param_fn),"parameter callback type");
ASSERT(sizeof(void*)==4&&sizeof(bStatus_t)==1&&sizeof(gapRole_States_t)==4,"RV32 scalar ABI");
ASSERT(sizeof(gattAttrType_t)==8&&offsetof(gattAttrType_t,uuid)==4,"UUID layout");
ASSERT(sizeof(gattAttribute_t)==16&&offsetof(gattAttribute_t,permissions)==8&&offsetof(gattAttribute_t,handle)==10&&offsetof(gattAttribute_t,pValue)==12,"attribute layout");
ASSERT(sizeof(gattServiceCBs_t)==12&&offsetof(gattServiceCBs_t,pfnReadAttrCB)==0&&offsetof(gattServiceCBs_t,pfnWriteAttrCB)==4&&offsetof(gattServiceCBs_t,pfnAuthorizeAttrCB)==8,"GATT callback layout");
ASSERT(sizeof(gapRolesCBs_t)==12&&offsetof(gapRolesCBs_t,pfnStateChange)==0&&offsetof(gapRolesCBs_t,pfnRssiRead)==4&&offsetof(gapRolesCBs_t,pfnParamUpdate)==8,"role callback layout");
ASSERT(sizeof(gattCharCfg_t)==4&&offsetof(gattCharCfg_t,value)==2,"CCCD storage layout");
ASSERT(ALIGN(gattAttrType_t)==4&&ALIGN(gattAttribute_t)==4&&ALIGN(gattServiceCBs_t)==4&&ALIGN(gapRolesCBs_t)==4&&ALIGN(gattCharCfg_t)==2,"RV32 candidate alignment");
ASSERT(offsetof(gapEstLinkReqEvent_t,connectionHandle)==10&&offsetof(gapTerminateLinkEvent_t,connectionHandle)==4,"selected event handle layouts");
static uint8_t probe_write(uint16_t h,gattAttribute_t*a,uint8_t*v,uint16_t n,uint16_t o,uint8_t method){(void)h;(void)a;(void)v;(void)n;(void)o;(void)method;return 255;}
static void probe_state(gapRole_States_t s,gapRoleEvent_t*e){(void)s;(void)e;}
static void probe_parameters(uint16_t h,uint16_t i,uint16_t l,uint16_t t){(void)h;(void)i;(void)l;(void)t;}
extern const gattServiceCBs_t probe_gatt_table={0,probe_write,0};
extern const gapRolesCBs_t probe_role_table={probe_state,0,probe_parameters};
extern const uint32_t probe_layout[]={sizeof(gattAttrType_t),sizeof(gattAttribute_t),offsetof(gattAttribute_t,permissions),offsetof(gattAttribute_t,handle),offsetof(gattAttribute_t,pValue),sizeof(gattServiceCBs_t),sizeof(gapRolesCBs_t),sizeof(gattCharCfg_t),sizeof(gapRoleEvent_t)};
#ifdef __cplusplus
}
#endif
