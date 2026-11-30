/* Readable C for original v4.1.60 0x141D6.. second-level opcode decode (image base 0x8000): reached from the command
 * dispatcher's default path once the id is found in an active slot. It routes the opcode to one of several handler
 * blocks:
 *   - opcode 160                       -> set_slot_flag(id, 0) (0x13BA6), then continue.
 *   - opcode 161, 163..167, 176        -> the defer/retry wrapper at 0x1423E.
 *   - opcode 162                       -> handler block at 0x14288.
 *   - opcode 168..175                  -> handler block at 0x14230.
 *   - opcode >= 177                    -> handler block at 0x1425E.
 *   - opcode < 160 (and not 162)       -> no command (return to epilogue 0x14098).
 * Only the decode layer is reconstructed here; the 0x1423E/0x14230/0x1425E/0x14288 blocks are reconstructed later.
 * Offline structural description only. */
#include <stdint.h>

typedef struct {
    void (*set_slot_flag)(uint32_t id, uint32_t val);                            /* 0x13BA6 */
    void (*blk_1423e)(uint32_t id, uint32_t opcode, void *ptr, uint32_t val);    /* 0x1423E */
    void (*blk_14288)(uint32_t id, uint32_t opcode, void *ptr, uint32_t val);    /* 0x14288 */
    void (*blk_14230)(uint32_t id, uint32_t opcode, void *ptr, uint32_t val);    /* 0x14230 */
    void (*blk_1425e)(uint32_t id, uint32_t opcode, void *ptr, uint32_t val);    /* 0x1425E */
} l2_env_t;

void command_second_level(const l2_env_t *e, uint32_t id, uint32_t opcode, void *ptr, uint32_t val) {
    if (opcode == 160) {
        e->set_slot_flag(id, 0);
        return;
    }
    if (opcode == 162) {
        e->blk_14288(id, opcode, ptr, val);
        return;
    }
    if (opcode == 161 || (opcode >= 163 && opcode <= 167) || opcode == 176) {
        e->blk_1423e(id, opcode, ptr, val);
        return;
    }
    if (opcode >= 168 && opcode <= 175) {
        e->blk_14230(id, opcode, ptr, val);
        return;
    }
    if (opcode >= 177) {
        e->blk_1425e(id, opcode, ptr, val);
        return;
    }
    /* opcode < 160: no command */
}
