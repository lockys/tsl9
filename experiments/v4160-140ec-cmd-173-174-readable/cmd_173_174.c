/* Readable C for original v4.1.60 0x140EC..0x14120 (opcode 174) and 0x1417A..0x141AA (opcode 173) (image base 0x8000):
 * two handlers of the main command dispatcher, reached for opcodes 174 and 173. Both first validate the payload via
 * 0x92F2(ptr, val & 0xFF); if it returns nonzero the command is dropped. Otherwise both register the follow-up
 * callback 0x13F88 via 0x90B0 and, when 0x81AA() reports busy, release via 0x9EF0(0). They then differ in the final
 * action:
 *   opcode 174: if busy, also call 0xE20C(); then acknowledge with send_byte(id, 174, 1) (0x13F66).
 *   opcode 173: run the reset handler reset_handler(id, 173) (0x1400C).
 * Offline structural description only. */
#include <stdint.h>

typedef struct {
    uint32_t (*validate)(void *ptr, uint32_t val);  /* 0x92F2 */
    void (*register_cb)(void (*fn)(void));          /* 0x90B0, fn = 0x13F88 */
    uint32_t (*busy)(void);                         /* 0x81AA */
    void (*release)(uint32_t a0);                   /* 0x9EF0 */
    void (*extra)(void);                            /* 0xE20C (174 only) */
    void (*send_byte)(uint32_t id, uint32_t channel, uint8_t val);  /* 0x13F66 (174) */
    void (*reset_handler)(uint32_t id, uint32_t arg);               /* 0x1400C (173) */
    void (*followup)(void);                         /* 0x13F88 */
} h_env_t;

void cmd_op174(const h_env_t *e, uint32_t id, void *ptr, uint32_t val) {
    if (e->validate(ptr, val & 0xFF) != 0)
        return;                                      /* payload rejected */
    e->register_cb(e->followup);
    if (e->busy() != 0) {
        e->release(0);
        e->extra();
    }
    e->send_byte(id, 174, 1);                        /* acknowledge */
}

void cmd_op173(const h_env_t *e, uint32_t id, void *ptr, uint32_t val) {
    if (e->validate(ptr, val & 0xFF) != 0)
        return;
    e->register_cb(e->followup);
    if (e->busy() != 0)
        e->release(0);
    e->reset_handler(id, 173);
}
