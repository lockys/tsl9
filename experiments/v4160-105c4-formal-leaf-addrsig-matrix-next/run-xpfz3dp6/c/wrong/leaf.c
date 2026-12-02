#include <stdint.h>
#ifdef __cplusplus
extern "C"
#endif
uint32_t tsl9_feature_state_records_provider_105c4(const volatile uint8_t *p)
{
    return p[3] == 4;
}

#ifdef __cplusplus
extern "C"
#endif
uint32_t other_leaf(const volatile uint8_t *);

__attribute__((used)) uint32_t (*taken_pointer)(const volatile uint8_t *) = other_leaf;
