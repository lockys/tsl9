/* Readable C for the cmd==168 stage (0x14122) of original v4.1.60 dispatcher 0x14056.
 * Offline structural description only. Slice 3 of the 0x14056 reconstruction.
 *
 * Reached from the entry classifier when cmd == 168. It requires the length field a3 == 4 and
 * then compares the 4-byte record field `rec[0..3]` (rec = the saved a2) byte-by-byte: each
 * byte must equal either the live connection's byte conn[12+i] (conn = *(void**)(gp+84)) or the
 * corresponding byte of the constant 0x62426141 (little-endian {0x41,0x61,0x42,0x62}). On the
 * first byte that matches neither, it reports a negative result and returns; if all four match
 * it invokes the two accept handlers.
 *
 *   0x13F66(a0, code, a2) : notify (here code=168, a2=0 on mismatch)
 *   0x13E0E(a0, 1)        : accept handler A
 *   0x13DD4(0)            : accept handler B
 *   s1 = original a0, s0 = original a2 (the record), a3 = length field
 */
#include <stdint.h>

extern uint8_t *g_conn;    /* *(uint8_t**)(gp+84) */
extern void notify_13f66(uint32_t a0, uint32_t code, uint32_t a2);
extern void accept_13e0e(uint32_t a0, uint32_t a1);
extern void accept_13dd4(uint32_t a0);

void cmd_168_stage_14122(uint32_t a0 /*s1*/, const uint8_t *rec /*s0*/, uint32_t a3) {
    if (a3 != 4u) {
        return;                                   /* length field must be 4 */
    }
    static const uint8_t konst[4] = {0x41, 0x61, 0x42, 0x62};  /* 0x62426141 LE */
    const uint8_t *conn = g_conn;
    for (int i = 0; i < 4; i++) {
        uint8_t v = rec[i];
        if (v != conn[12 + i] && v != konst[i]) {
            notify_13f66(a0, 168u, 0u);           /* field did not match -> negative notify */
            return;
        }
    }
    accept_13e0e(a0, 1u);
    accept_13dd4(0u);
}
