/* Readable C for original v4.1.60 0x11570..0x11628.. (image base 0x8000): the frame-type 13 handler, an advertising/
 * scan-response frame parser. It registers the sender key (conn_register, 0x11266), then looks for three TLV records
 * in the frame and dispatches each: a tag-9 status record (resent as a 34-byte frame), a tag-9 "CMT4" command record
 * (parsed to event_store, 0x114E2), and a tag-255 "TE" record (rate-limited event_store). TLV lookups use tlv_find
 * (0x10CE0). Byte literals are ASCII ('C'=67 ...). Offline structural description only. */
#include <stdint.h>

typedef struct {
    void     (*conn_register)(uint8_t tag, const uint8_t *key);               /* 0x11266 */
    uint32_t (*tlv_find)(const uint8_t *frame, uint8_t tag, uint8_t **val, uint8_t *len); /* 0x10CE0 */
    void     (*memset34)(void *dst, uint32_t v, uint32_t n);                  /* 0x8520 */
    void     (*fill)(void *dst, uint32_t v, uint32_t n);                      /* +72 */
    void     (*copy)(void *dst, const void *src, uint32_t n);                 /* +76 */
    uint32_t (*p60)(const void *a, const void *b, uint32_t n);                /* +60 */
    void     (*send_13e98)(uint16_t dest, uint32_t a1, const void *buf, uint32_t n);      /* 0x13E98 */
    uint32_t (*now)(void);                                                    /* 0x81B0 */
    void     (*event_store)(uint32_t a0, uint16_t a1, uint8_t a2);            /* 0x114E2 */
} ap_env_t;

/* small static buffers the original parks in RAM; here they are opaque pointers supplied by the caller */
typedef struct {
    uint8_t  gate_bfd8;     /* RAM 0x2000BFD8 */
    uint8_t  hb_bfd8b;      /* RAM 0x2000BFD4+4 (same byte as gate, read again below) */
    uint16_t dest_bfda;     /* RAM 0x2000BFDA */
    uint32_t last336;       /* GP+336 */
    uint8_t *scratch_c010;  /* RAM 0x2000C010 (22 bytes) */
    uint8_t *scratch_c028;  /* RAM 0x2000C028 (15 bytes) */
} ap_ram_t;

void adv_frame_parse(const ap_env_t *e, ap_ram_t *ram, const uint8_t *f) {
    uint8_t *val; uint8_t len;
    uint32_t id = 0;        /* shared saved register s1: CMT4 may leave its id here for the TE block */

    e->conn_register(f[4], f + 5);

    /* --- tag 9: status record -> resend as a 34-byte frame ---------------------------------------------------------- */
    if (ram->gate_bfd8 && f[3] != 3 && e->tlv_find(f, 9, &val, &len) == 0) {
        uint8_t buf[34];
        uint8_t n = len;
        e->memset34(buf, 0, 34);
        e->fill(buf, 0, 34);
        buf[0] = 3;
        buf[1] = ram->gate_bfd8;
        buf[2] = f[11];
        buf[3] = f[4];
        e->copy(buf + 4, f + 5, 6);
        if (n > 22) n = 23;                                 /* clamp */
        e->copy(buf + 10, val, n);
        e->send_13e98(ram->dest_bfda, 240, buf, 34);
    }

    /* --- tag 9: "CMT4" command record -> event_store ---------------------------------------------------------------- */
    if (e->tlv_find(f, 9, &val, &len) == 0 && len == 22
        && val[0] == 'C' && val[1] == 'M' && val[2] == 'T' && val[3] == '4'
        && (val[4] == '5' || ((uint8_t)(val[4] - 75) & 0xF7u) == 0)
        && (val[5] == '3' || val[5] == '0')
        && val[7] == 45) {
        uint16_t num = 0;
        uint8_t variant = 0;
        if (e->p60(ram->scratch_c010, val, 22) == 0) {      /* not a duplicate of the last one */
            e->copy(ram->scratch_c010, val, 22);
            id = ((uint32_t)f[5] << 24) | ((uint32_t)f[6] << 16) | ((uint32_t)f[7] << 8) | val[6];
            for (int i = 8; i < 12; i++) {
                uint8_t c = val[i];
                if ((uint8_t)(c - 48u) <= 9u) num = (uint16_t)(num * 10u + (c - 48u));
            }
            variant = (val[4] == 83);
        }
        e->event_store(id, num, variant);                   /* id stays 0 on the duplicate path */
    }

    /* --- tag 255: "TE" record -> event_store; the record is only copied / id recomputed when fresh and not rate-
     *     limited, but event_store and the 0x2000C... timestamp update happen on every matching "TE" record -------- */
    if (e->tlv_find(f, 255, &val, &len) == 0 && len == 15
        && val[0] == 'T' && val[1] == 'E' && val[4] == 191 && val[5] == 170) {
        uint32_t t = e->now();
        if (t - ram->last336 > 349u && e->p60(ram->scratch_c028, val, 15) == 0) {
            e->copy(ram->scratch_c028, val, 15);
            id = ((uint32_t)f[5] << 24) | ((uint32_t)f[6] << 16) | ((uint32_t)f[7] << 8) | val[3];
        }
        ram->last336 = t;
        e->event_store(id, 0, 0);
    }
}
