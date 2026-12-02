#ifndef FLOW_MODEL_H
#define FLOW_MODEL_H
#include <stdint.h>
struct result { uint32_t a0, a1, a2, ra, next_pc; };
void flow(uint8_t frame[60], uint32_t sp, uint32_t slot, struct result *r);
#endif
