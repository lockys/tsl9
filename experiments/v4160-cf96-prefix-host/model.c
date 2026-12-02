#include "model.h"

cf96_result cf96_prefix(const uint8_t *input, uint8_t *mode, const uint8_t *gp_e4)
{
    cf96_result result;
    uint8_t old;

    result.value = (uint8_t)(input[5] >> 5);
    if (*mode == result.value) {
        result.edge = CF96_EQUAL_CFF4;
        return result;
    }
#ifdef TEST_STALE_GP_MUTANT
    old = *gp_e4; /* Deliberately wrong: the target reads after the store. */
    *mode = result.value;
#else
    *mode = result.value;
    old = *gp_e4;
#endif
    result.edge = (((unsigned)old - 1u) & 255u) <= 3u
        ? CF96_IN_RANGE_CFC8 : CF96_OUT_OF_RANGE_D030;
    return result;
}
