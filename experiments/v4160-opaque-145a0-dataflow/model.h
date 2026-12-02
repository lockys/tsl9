#ifndef MODEL_H
#define MODEL_H
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif
struct outcome { uint32_t a0,a1,a2,a4,a5; };
void pack_frame(uint8_t frame[60], uint32_t sp, struct outcome *out);
#ifdef __cplusplus
}
#endif
#endif
