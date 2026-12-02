#ifndef MODEL_H
#define MODEL_H
#include <stdint.h>
typedef uint32_t (*callee_b6f4)(uint32_t value, void *context);
typedef struct { uint32_t a0, a1, a2; } continuation_args;
continuation_args model_149fc(volatile uint8_t *byte, callee_b6f4 call, void *context);
#endif
