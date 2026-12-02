#include <stdint.h>

/* Conditional snapshot model; frame and registers are independent objects. */
uint32_t model(uint32_t *r, uint8_t *frame) {
    uint32_t v;
    r[15] = frame[52]; r[14] = frame[51]; r[13] = 8;
    v = (r[15] << 8) | r[14]; r[15] = v;
    frame[36] = (uint8_t)v; frame[37] = (uint8_t)(v >> 8);
    r[15] = frame[54]; r[14] = frame[53]; r[12] = r[2] + 36u;
    v = (r[15] << 8) | r[14]; r[15] = v;
    frame[38] = (uint8_t)v; frame[39] = (uint8_t)(v >> 8);
    r[15] = frame[56]; r[14] = frame[55]; r[11] = 210;
    v = (r[15] << 8) | r[14]; r[15] = v;
    frame[40] = (uint8_t)v; frame[41] = (uint8_t)(v >> 8);
    return 0x14736u;
}
