/* Readable C for original v4.1.60 0x1316A..0x131C0 (image base 0x8000): clears the first 112 bytes of the block at RAM
 * 0x2000C29C, writes a few fixed fields, copies the 4-byte literal "1234" into offset +12 of the record pointed to by
 * the global at gp+84, then tail-calls the snapshot-and-transmit at 0x13138 (block 0x2000C29C -> 0x9C0A -> 0x8077A00).
 * Offline structural description only. */
#include <stdint.h>

typedef struct {
    void (*fill)(void *dst, uint32_t v, uint32_t n);         /* +72 */
    void (*copy)(void *dst, const void *src, uint32_t n);    /* +76 */
    void (*transmit_9c0a)(uint32_t dst, const void *buf);    /* 0x9C0A */
} p6_env_t;

#define BLOCK  0x2000C29Cu
#define TARGET 0x8077A00u
#define LEN    112u

/* record_ptr = *(void **)(gp + 84); the firmware's active-record pointer. */
void preset6_init_transmit(const p6_env_t *e, uint8_t *block /* 0x2000C29C */, uint8_t *record_ptr) {
    static const uint8_t TAG[4] = { '1', '2', '3', '4' };   /* rodata @0x1A69C */

    e->fill(block, 0, LEN);
    *(uint16_t *)(block + 2) = 0x0FFFu;   /* sh */
    block[4] = 1;                         /* sb */
    *(uint16_t *)(block + 8) = 0x0101u;   /* sh (257) */

    e->copy(record_ptr + 12, TAG, 4);

    /* tail-call 0x13138: snapshot the 112-byte block and transmit */
    {
        uint8_t buf[LEN];
        e->copy(buf, block, LEN);
        e->transmit_9c0a(TARGET, buf);
    }
}
