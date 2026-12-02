/* Candidate SDK layout only. No target function, canonical provider or ABI claim. */
#include <stdint.h>
#include <stddef.h>
#include "../../tsl9-function-hardware/hardware/wchble_rom.h"
#ifdef __cplusplus
#define ASSERT static_assert
#else
#define ASSERT _Static_assert
#endif
ASSERT(sizeof(void *) == 4, "RV32 pointer model");
ASSERT(sizeof(gattAttrType_t) == 8, "candidate UUID descriptor");
ASSERT(offsetof(gattAttrType_t, len) == 0, "candidate len");
ASSERT(offsetof(gattAttrType_t, uuid) == 4, "candidate uuid pointer");
ASSERT(sizeof(gattAttribute_t) == 16, "candidate attribute stride");
ASSERT(offsetof(gattAttribute_t, permissions) == 8, "candidate permissions");
ASSERT(offsetof(gattAttribute_t, handle) == 10, "candidate handle");
ASSERT(offsetof(gattAttribute_t, pValue) == 12, "candidate value pointer");
ASSERT(sizeof(gattServiceCBs_t) == 12, "candidate service callback record");
ASSERT(offsetof(gattServiceCBs_t, pfnReadAttrCB) == 0, "candidate read slot");
ASSERT(offsetof(gattServiceCBs_t, pfnWriteAttrCB) == 4, "candidate write slot");
ASSERT(offsetof(gattServiceCBs_t, pfnAuthorizeAttrCB) == 8, "candidate authorize slot");
ASSERT(sizeof(gapRolesCBs_t) == 12, "candidate GAP role callback record");
ASSERT(offsetof(gapRolesCBs_t, pfnStateChange) == 0, "candidate state slot");
ASSERT(offsetof(gapRolesCBs_t, pfnRssiRead) == 4, "candidate RSSI slot");
ASSERT(offsetof(gapRolesCBs_t, pfnParamUpdate) == 8, "candidate parameter update slot");
