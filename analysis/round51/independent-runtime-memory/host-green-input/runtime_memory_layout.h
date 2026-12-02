#ifndef TSL9_RUNTIME_MEMORY_LAYOUT_H
#define TSL9_RUNTIME_MEMORY_LAYOUT_H
#include <stddef.h>
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif
/* Offline recognizer for the two observed reset instruction shapes.
 * It decodes operands only; never executes/emulates code, reads target RAM,
 * or asserts physical RAM/ROM, completed initialization, ABI or OTA readiness.
 * No linker symbols or memory allocations are generated. */
typedef struct {
 uint32_t reset, gp, sp, data_load, data_start, data_end;
 uint32_t bss_start, bss_end, vector, mtvec_value;
 uint32_t clock_entry, runtime_entry, rom_entry;
 uint32_t data_bytes, bss_bytes, numeric_gap_to_sp;
} rml_layout;
typedef enum {RML_OK=0,RML_BAD_ARGUMENT=1,RML_BAD_PATTERN=2,
 RML_BAD_LAYOUT=3,RML_OUTSIDE_IMAGE=4} rml_status;
typedef enum {RML_RANGE_OUTSIDE=0,RML_RANGE_DATA=1,RML_RANGE_BSS=2,
 RML_RANGE_CROSSES=3,RML_RANGE_EMPTY=4,RML_RANGE_WRAP=5} rml_range;
/* Exactly148 bytes; image extents describe the supplied fixed file.
 * Output is zeroed on failure when non-null. */
rml_status rml_decode_reset(const unsigned char *,size_t,uint32_t,
 uint32_t,uint32_t,rml_layout *);
rml_range rml_classify_range(const rml_layout *,uint32_t,uint32_t);
#ifdef __cplusplus
}
#endif
#endif
