/* Readable C for original v4.1.60 0x14056.. first-level decode (image base 0x8000): the entry classifier of the main
 * command dispatcher. Given (id, opcode, ptr, val) it routes by opcode:
 *   - opcode in {'E'(69),'R'(82),'S'(83),'U'(85),'W'(87)} -> forward to 0x9C4A(id, opcode, ptr, val) and return.
 *   - opcode 168 -> handler at 0x14122.
 *   - opcode 173 -> handler at 0x1417A.
 *   - opcode 174 -> handler at 0x140EC.
 *   - anything else -> the default record-lookup path at 0x140BA.
 * Only this first-level decode is reconstructed here; the 168/173/174/default handlers (and the second-level opcode
 * switch they reach) are reconstructed in later batches. Offline structural description only. */
#include <stdint.h>

typedef struct {
    void (*forward)(uint32_t id, uint32_t opcode, void *ptr, uint32_t val);  /* 0x9C4A */
    void (*handle_168)(uint32_t id, uint32_t opcode, void *ptr, uint32_t val);     /* 0x14122 */
    void (*handle_173)(uint32_t id, uint32_t opcode, void *ptr, uint32_t val);     /* 0x1417A */
    void (*handle_174)(uint32_t id, uint32_t opcode, void *ptr, uint32_t val);     /* 0x140EC */
    void (*handle_default)(uint32_t id, uint32_t opcode, void *ptr, uint32_t val); /* 0x140BA */
} cd_env_t;

void command_dispatch(const cd_env_t *e, uint32_t id, uint32_t opcode, void *ptr, uint32_t val) {
    switch (opcode) {
    case 69: case 82: case 83: case 85: case 87:   /* E R S U W: direct forward */
        e->forward(id, opcode, ptr, val);
        return;
    case 168:
        e->handle_168(id, opcode, ptr, val);
        return;
    case 173:
        e->handle_173(id, opcode, ptr, val);
        return;
    case 174:
        e->handle_174(id, opcode, ptr, val);
        return;
    default:
        e->handle_default(id, opcode, ptr, val);
        return;
    }
}
