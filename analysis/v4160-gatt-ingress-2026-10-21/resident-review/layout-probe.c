/* Candidate SDK declarations only: syntax checks, never target execution. */
#include <stddef.h>
#include "../../tsl9-function-hardware/hardware/wchble_rom.h"
_Static_assert(sizeof(void *) == 4, "RV32 pointer projection");
_Static_assert(sizeof(gattAttrType_t) == 8, "candidate type bytes");
_Static_assert(offsetof(gattAttrType_t, len) == 0, "candidate UUID length");
_Static_assert(offsetof(gattAttrType_t, uuid) == 4, "candidate UUID pointer");
_Static_assert(sizeof(gattAttribute_t) == 16, "candidate attribute bytes");
_Static_assert(offsetof(gattAttribute_t, type) == 0, "candidate type field");
_Static_assert(offsetof(gattAttribute_t, permissions) == 8, "candidate permissions");
_Static_assert(offsetof(gattAttribute_t, handle) == 10, "candidate handle");
_Static_assert(offsetof(gattAttribute_t, pValue) == 12, "candidate value pointer");
_Static_assert(sizeof(gattServiceCBs_t) == 12, "candidate callback bytes");
_Static_assert(offsetof(gattServiceCBs_t, pfnReadAttrCB) == 0, "candidate read callback");
_Static_assert(offsetof(gattServiceCBs_t, pfnWriteAttrCB) == 4, "candidate write callback");
_Static_assert(offsetof(gattServiceCBs_t, pfnAuthorizeAttrCB) == 8, "candidate authorization callback");
_Static_assert(GATT_PERMIT_AUTHOR_WRITE == 32, "candidate permission mask");
_Static_assert(ATT_ERR_INSUFFICIENT_AUTHOR == 8, "candidate error return");
_Static_assert(ATT_BT_UUID_SIZE == 2, "candidate UUID16 length");
_Static_assert(FUNCITON_BASE_ADDRESSS + 63 * 4 == 0x40130, "candidate registration slot");
_Static_assert(FUNCITON_BASE_ADDRESSS + 68 * 4 == 0x40144, "candidate CCC slot");
_Static_assert(FUNCITON_BASE_ADDRESSS + 6 * 4 == 0x4004c, "candidate copy slot");
_Static_assert(FUNCITON_BASE_ADDRESSS + 13 * 4 == 0x40068, "candidate release slot");
_Static_assert(FUNCITON_BASE_ADDRESSS + 15 * 4 == 0x40070, "candidate allocation slot");
_Static_assert(__builtin_types_compatible_p(pfnGATTWriteAttrCB_t,
    uint8_t (*)(uint16_t, gattAttribute_t *, uint8_t *, uint16_t, uint16_t, uint8_t)),
    "candidate write callback signature");
