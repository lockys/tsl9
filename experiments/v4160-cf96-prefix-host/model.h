#ifndef CF96_PREFIX_MODEL_H
#define CF96_PREFIX_MODEL_H

#include <stdint.h>

typedef enum {
    CF96_EQUAL_CFF4,
    CF96_IN_RANGE_CFC8,
    CF96_OUT_OF_RANGE_D030
} cf96_edge;

typedef struct {
    cf96_edge edge;
    uint8_t value; /* input[5] >> 5, including on the equality edge */
} cf96_result;

/* gp_e4 points directly to the byte at gp+0xe4, not to the gp base. */
cf96_result cf96_prefix(const uint8_t *input, uint8_t *mode, const uint8_t *gp_e4);

#endif
