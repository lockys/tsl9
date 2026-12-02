#ifndef MODEL_140BA_H
#define MODEL_140BA_H
#include <stdint.h>

typedef struct {
    uint32_t read2_required, s1, a3, a4, a5, target;
} projection_140ba;

/* second is a supplied value, not a memory read; irrelevant on first edge. */
projection_140ba model_140ba(uint32_t s1, uint16_t first, uint16_t second);
#endif
