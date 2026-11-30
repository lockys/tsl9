/* Readable C for original v4.1.60 0x119C8 (image base 0x8000), the a1-sign-negative entry path: the inbound packet
 * entry. It fetches a packet (provider +108), validates its header (byte0 == 176), matches the 16-bit handle at
 * byte2 against the 3-entry slot table (RAM 0x2000BFEC), and routes to the sub-type dispatch keyed on byte4. The
 * sub-type dispatch body (the "KRemote"/"Insta360 GPS Remote" command parser) is a separate batch. All return paths
 * yield 0x8000 ^ flags. Offline structural description only. */
#include <stdint.h>

typedef struct {
    uint8_t *(*alloc108)(void);                              /* +108: fetch the current packet (NULL if none) */
    void     (*free104)(void *packet);                       /* +104 */
    void     (*p300)(void *a0, uint8_t subtype);             /* +300 */
    void     (*dispatch_subtype)(uint8_t *packet, uint32_t slot_idx);  /* inline at 0x1244E (separate batch) */
} pe_env_t;

typedef struct { uint16_t pad0; uint16_t handle; uint8_t rest[8]; } slot_t;

enum { HDR_OK = 176 };

uint32_t conn_event_parse(const pe_env_t *e, uint32_t flags, const slot_t *slots) {
    uint8_t *packet = e->alloc108();
    uint32_t handle;
    int idx;

    if (!packet) return 0x8000u ^ flags;
    if (packet[0] != HDR_OK) {
        e->free104(packet);
        return 0x8000u ^ flags;
    }

    handle = (uint32_t)packet[2] | ((uint32_t)packet[3] << 8);
    if (slots[0].handle == handle) idx = 0;
    else if (slots[1].handle == handle) idx = 1;
    else if (slots[2].handle == handle) idx = 2;
    else idx = -1;

    if (idx >= 0) {
        e->dispatch_subtype(packet, (uint32_t)idx);         /* inline sub-type handler keyed on packet[4] */
    }
    /* common exit (0x1240C): notify, free, return */
    e->p300(packet + 8, packet[4]);
    e->free104(packet);
    return 0x8000u ^ flags;
}
