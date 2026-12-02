/* Candidate header layout only. Compilation does not identify the device or
 * prove that its installed resident uses this SDK ABI. Never executed. */
#include <stddef.h>
#include "../../tsl9-function-hardware/hardware/wchble_rom.h"
_Static_assert(sizeof(void *)==4,"RV32 pointers required");
_Static_assert(sizeof(bleConfig_t)==64,"candidate record size");
_Static_assert(offsetof(bleConfig_t,MEMAddr)==0,"MEMAddr");
_Static_assert(offsetof(bleConfig_t,MEMLen)==4,"MEMLen");
_Static_assert(offsetof(bleConfig_t,SNVAddr)==8,"SNVAddr");
_Static_assert(offsetof(bleConfig_t,SNVBlock)==12,"SNVBlock");
_Static_assert(offsetof(bleConfig_t,TxNumEvent)==18,"TxNumEvent");
_Static_assert(offsetof(bleConfig_t,tsCB)==44,"tsCB");
_Static_assert(offsetof(bleConfig_t,rcCB)==48,"rcCB");
_Static_assert(offsetof(bleConfig_t,readFlashCB)==56,"readFlashCB");
_Static_assert(offsetof(bleConfig_t,writeFlashCB)==60,"writeFlashCB");
