/* Data-only proposal, not an ABI replacement. Caller supplies a writable object. */
#include <stddef.h>
#include <stdint.h>

int prologue_frame(uint8_t *frame, size_t length, uint32_t s0, uint32_t s1,
                   uint32_t s2, uint32_t ra, uint32_t s3)
{
    if (frame == NULL || length < 192) return 0;
    const unsigned offsets[5] = {184, 180, 176, 188, 172};
    const uint32_t values[5] = {s0, s1, s2, ra, s3};
    for (unsigned i = 0; i < 5; ++i)
        for (unsigned b = 0; b < 4; ++b)
            frame[offsets[i] + b] = (uint8_t)(values[i] >> (8 * b));
    return 1;
}
