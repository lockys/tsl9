#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif
#ifdef _WIN32
__declspec(dllexport)
#endif
uint32_t dispatch(uint32_t r[32]) {
    r[14] = 2u;
    if (r[15] == r[14]) return 0x14c50u;
    r[14] = 3u;
    if (r[15] != r[14]) return 0x14098u;
    return 0x14ba8u;
}
#ifdef __cplusplus
}
#endif
