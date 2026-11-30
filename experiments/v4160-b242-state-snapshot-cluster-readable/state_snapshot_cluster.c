/* Readable C for original v4.1.60 functions 0xB242 / 0xB5C6 / 0xB5E0 (image base 0x8000).
 * State-snapshot / reset helpers for the connection change-detection state block at 0x2000BEEC.
 * Offline structural description only.
 *
 *   0xB242(): tail provider+72(&gp[196], 0, 3);     // zero the 3-byte gp[196] block
 *   0xB5C6(): [0x2000BEEF] = [0x2000BEEE]; [0x2000BEED] = [0x2000BEEC];  // shift current -> previous
 *   0xB5E0(): tail provider+72(0x2000BEEC, 0, 16);  // zero the 16-byte change-detection block
 */
#include <stdint.h>

extern uint8_t g_s_cur0;   /* [0x2000BEEC] */
extern uint8_t g_s_prev0;  /* [0x2000BEED] */
extern uint8_t g_s_cur1;   /* [0x2000BEEE] */
extern uint8_t g_s_prev1;  /* [0x2000BEEF] */

typedef struct {
    void (*fill_72)(void *dst, uint32_t val, uint32_t len);   /* provider +72 */
} snap_env_t;

void zero_gp196_b242(const snap_env_t *e, uint8_t *gp196) {
    e->fill_72(gp196, 0, 3);   /* tail */
}

void snapshot_shift_b5c6(void) {
    g_s_prev1 = g_s_cur1;   /* [0x2000BEEF] = [0x2000BEEE] */
    g_s_prev0 = g_s_cur0;   /* [0x2000BEED] = [0x2000BEEC] */
}

void zero_state_block_b5e0(const snap_env_t *e) {
    e->fill_72((void *)0x2000BEECu, 0, 16);   /* tail */
}
