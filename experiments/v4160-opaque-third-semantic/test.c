#include <stdint.h>
#include <stdio.h>
uint32_t select_pc(uint16_t, uint32_t *, uint32_t *);
int main(void) {
    uint32_t i, value = 0xdeadbeefu;
    const uint16_t cases[] = {0, 1, 0x1000u, 0x2000u, 0xffffu};
    for (i = 0; i < sizeof(cases) / sizeof(cases[0]); ++i) {
        if (select_pc(cases[i], &value, &value) != 0 || value != 0xdeadbeefu ||
            select_pc(cases[i], NULL, &value) != 0 || value != 0xdeadbeefu ||
            select_pc(cases[i], &value, NULL) != 0 || value != 0xdeadbeefu ||
            select_pc(cases[i], NULL, NULL) != 0 || value != 0xdeadbeefu) return 2;
    }
    for (i = 0; i < 65536u; ++i) {
        uint32_t a4 = 0xdeadbeefu, a5 = 0xdeadbeefu;
        uint32_t pc = select_pc((uint16_t)i, &a4, &a5);
        uint32_t want = i == 0x1000u ? 0x1482eu : i == 0x2000u ? 0x14838u : i ? 0x14848u : 0x14812u;
        if (pc != want || a5 != i || a4 != (i == 0x1000u ? 0x1000u : 0x2000u)) {
            fprintf(stderr, "failure at %u\n", (unsigned)i);
            return 1;
        }
    }
    return 0;
}
