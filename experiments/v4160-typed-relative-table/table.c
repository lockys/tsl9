#include <stdint.h>

/* Fixed coordinates are diagnostic constants, not linked target symbols. */
#ifndef TARGET0
#define TARGET0 0x1452e
#endif
#ifndef TARGET1
#define TARGET1 0x1453e
#endif
#ifndef TARGET2
#define TARGET2 0x1454a
#endif
#ifndef TARGET3
#define TARGET3 0x1473e
#endif
#ifndef TARGET4
#define TARGET4 0x14748
#endif
#define TABLE_BASE 0x1a6a4

/* extern supplies external linkage in both C and C++. */
extern const int32_t relative_table[5];
__attribute__((section(".rodata.relative_table"), used, aligned(4)))
const int32_t relative_table[5] = {
    TARGET0 - TABLE_BASE, TARGET1 - TABLE_BASE, TARGET2 - TABLE_BASE,
    TARGET3 - TABLE_BASE, TARGET4 - TABLE_BASE
};
