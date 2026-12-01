/* Readable C for the C0 FILTER prefix guard + mode router (0x147E4), v4.1.60.
 * Offline structural description only. Reached from the 0xC0 dispatch when the payload length
 * is not 1 (C0 FF FF <mode> selected-ID receive; HARDWARE-LOG-PROTOCOL.md). s0 = record, s1 =
 * handle.
 *
 *   if (rec[0] != 0xFF || rec[1] != 0xFF) goto 0x1491A;   // require the FF FF filter prefix
 *   report_13ba6(s1, 2);
 *   can_filter_begin_1070a();
 *   mode = LE16(rec[2..3]);
 *   switch (mode):
 *     0x1000 -> 0x1482E  (enable stream slot 1)
 *     0x2000 -> 0x14838  (enable stream slot 2)
 *     0      -> 0x14812  (enable slot 0, reset 1/2, notify 188)
 *     else   -> 0x14848  (multi-ID filter loop over the remaining id list)
 *
 * This slice covers the guard + mode routing; the per-mode slot bodies and the multi-ID loop at
 * 0x14848 are separate. C0 forwards raw Tesla CAN frames; IDs are not decoded here.
 */
#include <stdint.h>

extern void report_13ba6(uint32_t handle, uint32_t sel);
extern void can_filter_begin_1070a(void);

enum c0_filter_target { F_SLOT1 = 0, F_SLOT2, F_SLOT0, F_MULTI, F_INVALID };

enum c0_filter_target can_filter_router_147e4(uint32_t handle /*s1*/, const uint8_t *rec /*s0*/) {
    if (rec[0] != 0xFFu || rec[1] != 0xFFu) {
        return F_INVALID;                 /* -> 0x1491A */
    }
    report_13ba6(handle, 2u);
    can_filter_begin_1070a();
    uint32_t mode = (uint32_t)rec[2] | ((uint32_t)rec[3] << 8);
    if (mode == 0x1000u) return F_SLOT1;  /* 0x1482E */
    if (mode == 0x2000u) return F_SLOT2;  /* 0x14838 */
    if (mode != 0u)      return F_MULTI;  /* 0x14848 */
    return F_SLOT0;                       /* 0x14812 */
}
