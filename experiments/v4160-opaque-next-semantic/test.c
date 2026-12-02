#include "model.h"
#include <stdio.h>
int main(void) {
    uint32_t i, j, k;
    const uint32_t a5s[] = {0, 1, UINT32_MAX, UINT32_C(0x7fffffff)};
    for (i = 0; i < 65536; ++i) {
        uint32_t a4 = UINT32_C(0xffff0000) | i;
        uint32_t next = a4 + UINT32_C(1);
        uint32_t a1s[] = {next, a4, 0, UINT32_C(0x7fffffff)};
        for (j = 0; j < 4; ++j) for (k = 0; k < 4; ++k) {
            result r = step(a1s[j], a4, a5s[k]);
            uint32_t pc = a1s[j] == next ? 0x14a9eU : 0x143b6U;
            if (r.a4 != next || r.a5 != a5s[k] + UINT32_C(1) || r.pc != pc) {
                fprintf(stderr, "mismatch %u %u %u\n", i, j, k);
                return 1;
            }
        }
    }
    puts("1048576 cases passed");
    return 0;
}
