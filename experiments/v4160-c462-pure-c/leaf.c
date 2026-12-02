#include <stdint.h>

extern volatile uint8_t state_byte __attribute__((visibility("hidden")));

unsigned leaf(void)
{
    return state_byte == 1;
}
