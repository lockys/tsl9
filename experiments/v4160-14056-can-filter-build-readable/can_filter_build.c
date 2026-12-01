/* Readable C for the C0 FILTER multi-ID bank builder (0x14848), v4.1.60.
 * Offline structural description only. Reached from the FILTER router when the mode halfword is
 * nonzero and not 0x1000/0x2000 (i.e. an explicit list of CAN IDs). s0 = record, s1 = handle,
 * s2 = payload length. Grounded in HARDWARE-LOG-PROTOCOL.md (C0 FF FF <id list>).
 *
 * Three stack filter banks are zeroed (via provider slot +72 memset), the ID list is binned by
 * CAN-ID range into the three banks, then each bank is committed to a receive stream slot via
 * 0x12ABE, and a notify (code 188) is issued.
 *
 *   count = (len - 2) / 2;                 // number of 16-bit IDs after the FF FF prefix
 *   for (i = 1..count) {                   // IDs at rec[2], rec[4], ...
 *       id = LE16(rec[2*i]);
 *       if      (id <= 0x7FF)   bank0[n0++] = id;   // standard 11-bit IDs
 *       else if (id & 0x1000)  bank1[n1++] = id;
 *       else if (id & 0x2000)  bank2[n2++] = id;
 *       // else: ignored
 *   }
 *   commit_12abe(0, bank0, 112);
 *   commit_12abe(1, bank1, 12);
 *   commit_12abe(2, bank2, 12);
 *   notify_13f66(s1, 188, 1);
 */
#include <stdint.h>

extern void commit_12abe(uint32_t slot, const uint16_t *bank, uint32_t len);
extern void notify_13f66(uint32_t handle, uint32_t code, uint32_t a2);

void can_filter_build_14848(const uint8_t *rec, uint32_t len, uint32_t handle,
                            uint16_t *bank0, uint16_t *bank1, uint16_t *bank2) {
    uint32_t count = (len - 2u) / 2u;
    unsigned n0 = 0, n1 = 0, n2 = 0;
    for (uint32_t i = 1; i <= count; i++) {
        uint16_t id = (uint16_t)(rec[2 * i] | (rec[2 * i + 1] << 8));
        if (id <= 0x7FFu)        bank0[n0++] = id;
        else if (id & 0x1000u)   bank1[n1++] = id;
        else if (id & 0x2000u)   bank2[n2++] = id;
    }
    commit_12abe(0u, bank0, 112u);
    commit_12abe(1u, bank1, 12u);
    commit_12abe(2u, bank2, 12u);
    notify_13f66(handle, 188u, 1u);
}
