/* Readable C for original v4.1.60 function at 0x8B6E..0x8B8E (image base 0x8000).
 * A thin one-byte command wrapper: it places the caller's byte argument on the stack and issues a
 * single-byte command with opcode 773 (0x305) through provider+372 (the command/attribute setter).
 * It is called from several advertising-control paths (0x8C36, 0x8C6E, 0x8C98). Offline structural
 * description only.
 *
 *   0x8B6E(val): uint8_t b = val; provider_372(773, 1, &b);
 */
#include <stdint.h>

#define CMD_OPCODE 773u   /* 0x305 */

typedef struct {
    void (*set_372)(uint32_t opcode, uint32_t len, const void *data);  /* provider +372 */
} cmd_env_t;

void cmd1_wrapper_8b6e(const cmd_env_t *env, uint32_t val) {
    uint8_t b = (uint8_t)val;
    env->set_372(CMD_OPCODE, 1u, &b);
}
