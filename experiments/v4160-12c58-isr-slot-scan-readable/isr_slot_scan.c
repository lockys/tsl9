/* Readable C for original v4.1.60 0x12C58.. (image base 0x8000): the ISR slot-scan dispatcher. It walks a 32-entry
 * pending-message table (at RAM 0x2000C038, 12-byte stride); for each non-empty slot it copies the entry out under an
 * interrupt-disable window, clears the slot, validates it (0x82D2), and — when it is the specific command frame
 * (hw==1 and bytes [2..4] == {4, 181, 98}) — dispatches on the selector byte [5]. Offline structural description only.
 *
 * The scan/copy/validate/decode core is differentially verified; the three sub-handlers (0x12D0E, 0x12D4C, 0x12D78,
 * which notify / forward via 0x820C / 0x9454 / 0x9B36 / 0x12ABE) are transcribed structurally and treated as leaves. */
#include <stdint.h>
#include <stddef.h>

#define SLOT_TABLE ((volatile uint8_t *)0x2000C038u)
#define IRQ_MASK 136u

typedef struct {
    void *(*copy)(void *dst, const void *src, uint32_t n);  /* provider +76 */
    uint32_t (*validate_82d2)(const void *entry);           /* 0x82D2 */
    void (*handler_a_12d78)(const uint8_t *buf);            /* 0x12D78 (hw != 1) */
    void (*handler_b_12d0e)(const uint8_t *buf);            /* 0x12D0E (selector 0) */
    void (*handler_c_12d4c)(const uint8_t *buf);            /* 0x12D4C (selector 90) */
} isr_env_t;

static void irq_disable(void) { /* csrc mstatus, IRQ_MASK */ }
static void irq_enable(void)  { /* csrs mstatus, IRQ_MASK */ }

void isr_slot_scan_12c58(const isr_env_t *e) {
    for (int k = 0; k < 32; k++) {
        volatile uint8_t *slot = &SLOT_TABLE[k * 12];
        uint16_t id = (uint16_t)(slot[0] | (slot[1] << 8));
        if (id == 0)
            continue;                 /* empty slot */

        uint8_t buf[12];
        irq_disable();
        e->copy(buf, (const void *)slot, 12);
        *(volatile uint16_t *)slot = 0;   /* release the slot */
        irq_enable();

        if (e->validate_82d2(buf) != 0)
            continue;                 /* invalid entry */

        uint16_t hw = (uint16_t)(buf[0] | (buf[1] << 8));
        if (hw != 1) {
            e->handler_a_12d78(buf);
            continue;
        }
        if (buf[2] == 4 && buf[3] == 181 && buf[4] == 98) {
            if (buf[5] == 0)
                e->handler_b_12d0e(buf);
            else if (buf[5] == 90)
                e->handler_c_12d4c(buf);
            /* else: unknown selector -> skip */
        }
        /* else: hw==1 but magic mismatch -> skip */
    }
}
