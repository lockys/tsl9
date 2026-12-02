#ifndef C7E8_MODEL_H
#define C7E8_MODEL_H
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif
/* Events are emitted synchronously, after the corresponding write. */
typedef void (*c7e8_event)(void *context, unsigned kind, unsigned value);
typedef struct {
    uint8_t enabled, secondary, config, index, countdown, out;
} c7e8_state;
enum { C7E8_INDEX = 1, C7E8_COUNTDOWN = 2, C7E8_HOOK = 3, C7E8_OUT = 4 };
/* Returns -1 without effects for the unsupported bit-2-set enabled path. */
int c7e8_run(c7e8_state *s, c7e8_event event, void *context);
#ifdef __cplusplus
}
#endif
#endif
