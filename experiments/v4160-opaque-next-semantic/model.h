#ifndef OPAQUE_NEXT_MODEL_H
#define OPAQUE_NEXT_MODEL_H
#include <stdint.h>
typedef struct { uint32_t a4, a5, pc; } result;
#ifdef __cplusplus
extern "C" {
#endif
result step(uint32_t a1, uint32_t a4, uint32_t a5);
#ifdef __cplusplus
}
#endif
#endif
