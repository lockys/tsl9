/* Readable C for original v4.1.60 0x14D5E.. frame-type decode (image base 0x8000): case 1 of the 0x14D2E dispatcher.
 * It reads the 16-bit frame type at *(s0) and routes (via a binary-search switch) to a per-type handler. Any unlisted
 * type <= 819 returns without action (0x14DA2); types > 819 continue into a higher-range subtree (0x14ED8). This
 * reconstruction captures the complete type -> handler-entry map for types <= 819; the handlers themselves are
 * reconstructed separately. Addresses that are not clean jump targets (several types fall through to an inline body
 * that calls helpers then tail-jumps) are given as the body-entry address. Offline structural description only. */
#include <stdint.h>

/* Returns the image address of the handler entry for frame type `t`, or 0 if `t` is unhandled (<=819). */
uint32_t frame_type_target(uint16_t t) {
    switch (t) {
    case 130: return 0x1505Cu;
    case 258: return 0x15068u;
    case 259: return 0x1507Eu;
    case 280: return 0x14DC2u;
    case 297: return 0x1508Au;
    case 306: return 0x15096u;
    case 325: return 0x150A6u;
    case 505: return 0x150B2u;
    case 524: return 0x14DEAu;
    case 553: return 0x150BEu;
    case 568: return 0x14E0Eu;
    case 579: return 0x150D0u;
    case 585: return 0x150DCu;
    case 599: return 0x150EEu;
    case 602: return 0x150FAu;
    case 605: return 0x14E42u;
    case 614: return 0x15106u;
    case 627: return 0x14E66u;
    case 658: return 0x15114u;
    case 659: return 0x1511Au;
    case 692: return 0x15126u;
    case 694: return 0x14EA8u;
    case 737: return 0x1512Cu;
    case 741: return 0x15138u;
    case 755: return 0x1513Cu;
    case 799: return 0x14ECCu;
    case 801: return 0x15148u;
    case 818: return 0x15154u;
    case 819: return 0x15176u;
    default:  return 0u;
    }
}
