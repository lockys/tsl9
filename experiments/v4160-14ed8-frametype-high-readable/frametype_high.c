/* Readable C for original v4.1.60 0x14ED8.. high-range frame-type decode (image base 0x8000): the subtree reached from
 * 0x14D5E for 16-bit frame types > 819. It routes each type to a per-type handler entry (binary-search switch); any
 * unlisted type returns (0x14DA2). This reconstruction captures the complete type -> handler-entry map for the high
 * range; handlers are reconstructed separately. Types that fall through to an inline body are given as the body-entry
 * address. Offline structural description only. */
#include <stdint.h>

uint32_t frame_type_target_high(uint16_t t) {
    switch (t) {
    case 820: return 0x15182u;
    case 825: return 0x14F0Cu;
    case 826: return 0x151A4u;
    case 850: return 0x14F30u;
    case 880: return 0x152D0u;
    case 921: return 0x152DCu;
    case 923: return 0x152E8u;
    case 925: return 0x14F6Au;
    case 947: return 0x151B6u;
    case 950: return 0x151D2u;
    case 962: return 0x151DEu;
    case 963: return 0x14F8Eu;
    case 978: return 0x1521Cu;
    case 984: return 0x15210u;
    case 991: return 0x1525Cu;
    case 994: return 0x15222u;
    case 995: return 0x14FC8u;
    case 1001: return 0x1522Eu;
    case 1013: return 0x14FECu;
    case 1021: return 0x1526Eu;
    case 1022: return 0x15262u;
    case 1025: return 0x1527Eu;
    case 1029: return 0x15026u;
    case 1250: return 0x1528Au;
    case 1251: return 0x1529Cu;
    case 1267: return 0x152AEu;
    case 1656: return 0x1504Au;
    case 1657: return 0x152BAu;
    case 2047: return 0x152F4u;
    default:  return 0u;
    }
}
