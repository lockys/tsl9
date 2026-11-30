/* Readable C for original v4.1.60 0x14122..0x14178 (image base 0x8000): the opcode-168 handler of the main command
 * dispatcher. It only proceeds when the value argument equals 4; then it compares the 4-byte field at `ptr[0..3]`
 * against two references, byte by byte: each byte must equal either the corresponding byte of the active record
 * (*(gp+84))[12..15] or the corresponding byte of the fixed 4-byte reference 0x62426141 (little-endian 41 61 42 62).
 * If every byte matches one of the two references, it activates the slot (slot_table_op(id, 1) at 0x13E0E) and runs
 * the tick handler (0x13DD4); any mismatch replies with send_byte(id, 168, 0) (0x13F66). Offline structural
 * description only; this is a field-equality check described structurally. */
#include <stdint.h>

typedef struct {
    void (*send_byte)(uint32_t id, uint32_t channel, uint8_t val);  /* 0x13F66 */
    void (*slot_table_op)(uint32_t id, uint32_t op);                /* 0x13E0E */
    void (*tick_handler)(uint32_t a0);                              /* 0x13DD4 */
} c168_env_t;

/* record = *(gp+84); the per-slot reference field is record[12..15]. */
void cmd_op168(const c168_env_t *e, uint32_t id, const uint8_t *ptr, uint32_t val,
               const uint8_t *record) {
    static const uint8_t REF[4] = { 0x41, 0x61, 0x42, 0x62 };   /* 0x62426141 */

    if (val != 4)
        return;

    for (int i = 0; i < 4; i++) {
        if (ptr[i] != record[12 + i] && ptr[i] != REF[i]) {
            e->send_byte(id, 168, 0);          /* mismatch */
            return;
        }
    }
    e->slot_table_op(id, 1);                   /* activate slot */
    e->tick_handler(0);
}
