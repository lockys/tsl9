/* Readable C for original v4.1.60 0x11D26..0x11D78 (image base 0x8000): the device-name cascade reached after a
 * "BT KeyBoard" name match. It checks the name against MK424, QGSQ and MINI_KEYBOARD (any mismatch funnels to the
 * shared 8-byte button parser at 0x11CDC), then BLE-M3 (match -> 0x11EE4, mismatch -> the 7-byte parser at 0x11D7C).
 * All three targets are separate batches. Offline structural description only. */
#include <stdint.h>

typedef struct {
    uint32_t (*p60)(const void *a, const void *b, uint32_t n);                /* +60: match -> 0 */
    void     (*button_parse)(uint8_t *name, const uint8_t *cmd, const uint8_t *key);  /* 0x11CDC */
    void     (*ble_m3_match)(uint8_t *name, const uint8_t *cmd, const uint8_t *key);  /* 0x11EE4 */
    void     (*ble_m3_cmd7)(uint8_t *name, const uint8_t *cmd, const uint8_t *key);   /* 0x11D7C */
} dc_env_t;

extern const uint8_t ROM_MK424[5];
extern const uint8_t ROM_QGSQ[4];
extern const uint8_t ROM_MINIKBD[13];
extern const uint8_t ROM_BLEM3[6];
const uint8_t ROM_MK424[5]    = { 'M', 'K', '4', '2', '4' };
const uint8_t ROM_QGSQ[4]     = { 'Q', 'G', 'S', 'Q' };
const uint8_t ROM_MINIKBD[13] = { 'M', 'I', 'N', 'I', '_', 'K', 'E', 'Y', 'B', 'O', 'A', 'R', 'D' };
const uint8_t ROM_BLEM3[6]    = { 'B', 'L', 'E', '-', 'M', '3' };

void device_cascade(const dc_env_t *e, uint8_t *name, const uint8_t *cmd, const uint8_t *key) {
    if (e->p60(ROM_MK424, name, 5) != 0 || e->p60(ROM_QGSQ, name, 4) != 0
        || e->p60(ROM_MINIKBD, name, 13) != 0) {
        e->button_parse(name, cmd, key);                    /* not one of these -> shared 8-byte button parser */
        return;
    }
    if (e->p60(ROM_BLEM3, name, 6) == 0) {
        e->ble_m3_match(name, cmd, key);                    /* BLE-M3 -> 0x11EE4 */
    } else {
        e->ble_m3_cmd7(name, cmd, key);                     /* 7-byte command parser at 0x11D7C */
    }
}
