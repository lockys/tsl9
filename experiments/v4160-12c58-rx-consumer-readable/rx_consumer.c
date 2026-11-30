/* Readable C for original v4.1.60 0x12C58.. (image base 0x8000): the RX-queue consumer. It walks the 32-slot table at
 * RAM 0x2000C038, atomically dequeues each occupied record (masking the IRQ bit via CSR 0x800), validates it (0x82D2)
 * and parses it: type-1 records matching "04 B5 62" route on byte 5 (0 -> 0x12D0E, 90 -> 0x12D4C); other types go to
 * 0x12D78. The three handler bodies are separate batches. Offline structural description only. */
#include <stdint.h>

typedef struct {
    void     (*copy)(void *dst, const void *src, uint32_t n);    /* +76 */
    uint32_t (*validate_82d2)(const void *buf);                  /* 0x82D2: 0 = good */
    void     (*cmd_other)(const uint8_t *buf);                   /* 0x12D78 (type != 1) */
    void     (*cmd_byte5_0)(const uint8_t *buf);                 /* 0x12D0E */
    void     (*cmd_byte5_90)(const uint8_t *buf);                /* 0x12D4C */
} rc_env_t;

typedef struct {
    uint16_t handle;    /* +0  0 = free */
    uint8_t  count;     /* +2  */
    uint8_t  data[8];   /* +3  */
    uint8_t  flag;      /* +11 */
} rc_rec_t;             /* 12 bytes */

enum { TABLE_SIZE = 32, IRQ_MASK = 136 };

/* CSR 0x800 bit `IRQ_MASK` gates the receive interrupt; clearing it makes the dequeue atomic against rx_isr. */
static inline void irq_off(void) { /* csrc 0x800, IRQ_MASK */ }
static inline void irq_on(void)  { /* csrs 0x800, IRQ_MASK */ }

void process_rx_queue(const rc_env_t *e, rc_rec_t *table) {
    for (int i = 0; i < TABLE_SIZE; i++) {
        uint8_t buf[12];
        if (table[i].handle == 0) continue;             /* empty slot */

        irq_off();
        e->copy(buf, &table[i], 12);
        table[i].handle = 0;                            /* free the slot */
        irq_on();

        if (e->validate_82d2(buf) != 0) continue;       /* bad record */
        if ((uint16_t)(buf[0] | (buf[1] << 8)) != 1) { e->cmd_other(buf); continue; }
        if (buf[2] != 4 || buf[3] != 181 || buf[4] != 98) continue;
        if (buf[5] == 0)       e->cmd_byte5_0(buf);
        else if (buf[5] == 90) e->cmd_byte5_90(buf);
    }
}
