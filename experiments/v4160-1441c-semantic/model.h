#ifndef MODEL_H
#define MODEL_H
#include <stdint.h>
typedef struct {
    void *context;
    uint8_t (*read4)(void *);
    void (*write4)(void *, uint8_t);
    void (*call13138)(void *);
    void (*call820c)(void *, uint32_t);
} callbacks;
#ifdef __cplusplus
extern "C" {
#endif
/* Returns the continuation address, not the result of the enclosing function. */
uint32_t continuation(const callbacks *cb);
#ifdef __cplusplus
}
#endif
#endif
