/* Readable C for original v4.1.60 0x1423E.. (image base 0x8000): the defer/retry wrapper for several second-level
 * command opcodes (161, 163..167, 176). It checks readiness via 0x81AA(): if the system is ready (nonzero), it
 * re-dispatches to the opcode's real handler; otherwise it schedules a retry of the follow-up 0x13F88 after 300 ticks
 * (0x9124) and returns. The re-dispatch (via the 0x141FA tree) maps:
 *   161 -> 0x149C2,  163 -> 0x14288,  164 -> 0x14A40,  165/166/167 -> 0x14382,  176 -> 0x143CA.
 * Only this wrapper is reconstructed here; the real handlers are reconstructed later. Offline structural description
 * only. */
#include <stdint.h>

typedef struct {
    uint32_t (*ready)(void);                                                     /* 0x81AA */
    void (*schedule)(void (*fn)(void), uint32_t a1, uint32_t delay, uint32_t a3); /* 0x9124 */
    void (*followup)(void);                                                      /* 0x13F88 */
    /* real handlers, reached only when ready */
    void (*h_149c2)(uint32_t id, uint32_t opcode, void *ptr, uint32_t val);
    void (*h_14288)(uint32_t id, uint32_t opcode, void *ptr, uint32_t val);
    void (*h_14a40)(uint32_t id, uint32_t opcode, void *ptr, uint32_t val);
    void (*h_14382)(uint32_t id, uint32_t opcode, void *ptr, uint32_t val);
    void (*h_143ca)(uint32_t id, uint32_t opcode, void *ptr, uint32_t val);
} df_env_t;

void cmd_defer(const df_env_t *e, uint32_t id, uint32_t opcode, void *ptr, uint32_t val) {
    if (e->ready() == 0) {
        e->schedule(e->followup, 0, 300, 0);   /* not ready: retry later */
        return;
    }
    switch (opcode) {                           /* ready: run the real handler now */
    case 161: e->h_149c2(id, opcode, ptr, val); return;
    case 163: e->h_14288(id, opcode, ptr, val); return;
    case 164: e->h_14a40(id, opcode, ptr, val); return;
    case 165: case 166: case 167: e->h_14382(id, opcode, ptr, val); return;
    case 176: e->h_143ca(id, opcode, ptr, val); return;
    }
}
