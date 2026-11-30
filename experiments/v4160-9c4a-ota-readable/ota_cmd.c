/* Readable C for original v4.1.60 0x9B4E..0x9E5C (image base 0x8000): the firmware-update ("OTA") command handler of the
 * device's own BLE service, plus its page read/write helpers. Offline structural description only.
 *
 * Commands (ASCII): 'S' open session, 'R' read page, 'W' write page, 'U' finish (restart), 'E' end/park.
 * Every command carries the 14-byte chip identity; a command is acted on only when it matches (uid_mismatch == 0) and, for
 * R/W/E, a session is open (GP+169). Pages are 1024 bytes at flash 0x08001000 + page*1024, limited to offsets <= 0x6F00. */
#include <stdint.h>

#define SESSION_OPEN_GP 169

typedef struct {
    uint8_t *(*alloc)(uint32_t n);                                     /* *(0x40070) */
    void     (*free_buf)(uint8_t *p);                                  /* *(0x40068) tail */
    void     (*copy)(void *dst, const void *src, uint32_t n);          /* *(0x4004C) */
    uint32_t (*uid_mismatch)(const uint8_t *id, uint32_t len);         /* 0x92F2 */
    void     (*send_frame)(uint32_t ch, uint32_t cmd, const uint8_t *data, uint32_t len);  /* 0x8A56 */
    void     (*reply_u8)(uint32_t ch, uint32_t cmd, uint32_t status);  /* 0x13F66 */
    void     (*reply_buf)(uint32_t ch, uint32_t cmd, const uint8_t *d, uint32_t n);        /* 0x13E98 */
    void     (*timer_start)(uint32_t cb, uint32_t repeat, uint32_t interval, uint32_t arg);/* 0x9124 */
    void     (*flash_unlock)(void);                                    /* 0x18E98 */
    void     (*flash_cfg)(uint32_t v);                                 /* 0x18E90 */
    void     (*flash_erase)(uint32_t addr);                            /* 0x18EC4 */
    void     (*flash_program)(uint32_t addr, const uint8_t *src);      /* 0x18EF2 */
    void     (*flash_lock)(void);                                      /* 0x18EB6 */
    void     (*gpio_setup)(uint32_t port, uint32_t pins, uint32_t speed); /* 0x9A24 */
    void     (*led_auto)(void);                                        /* 0x9AF0 (tail) */
} ota_env_t;

enum { CMD_S = 83, CMD_R = 82, CMD_W = 87, CMD_U = 85, CMD_E = 69 };
enum { CB_RELEASE_ALL = 0x8E18, CB_RESTART = 0x9EE0, CB_PARK = 0x99E8, CB_LED_FORCE = 0x9AD2 };
#define FLASH_PAGE0 0x20004u                      /* page 0 = (0x20004 << 10) = 0x08001000 */

/* 0x9B4E: LED output init. */
void led_init(const ota_env_t *e, uint8_t *manual /* GP+168 */, uint8_t cfg3) {
    *manual = 0;
    if (cfg3 & 16u) e->timer_start(CB_LED_FORCE, 0, 5000u, 0);
    e->gpio_setup(0x40010800u, 2, 16);
    e->led_auto();
}

/* 0x9C0A: write one 256-byte block (interrupts masked around the sequence). */
void flash_write256(const ota_env_t *e, uint32_t addr, const uint8_t *src) {
    e->flash_unlock(); e->flash_cfg(49u); e->flash_erase(addr); e->flash_program(addr, src); e->flash_lock();
}

/* 0x9B8E: send page `page` (2-byte big-endian index + 1024 bytes) with command `cmd` on channel `ch`. */
void page_send(const ota_env_t *e, uint32_t ch, uint32_t cmd, uint32_t page, const uint8_t *flash_window) {
    uint8_t *b = e->alloc(1026);
    if (!b) return;
    b[0] = (uint8_t)(page >> 8); b[1] = (uint8_t)page;
    e->copy(b + 2, flash_window, 1024);
    e->send_frame(ch, cmd, b, 1026);
    e->free_buf(b);
}

/* 0x9C4A: dispatcher. `session` = GP+169. `flash_at(addr)` maps a flash address to readable memory. */
void ota_command(const ota_env_t *e, uint32_t ch, uint32_t cmd, const uint8_t *d, uint32_t len,
                 uint8_t *session, const uint8_t *(*flash_at)(uint32_t addr)) {
    uint8_t reply[2];
    switch (cmd) {
    case CMD_S: {
        reply[0] = d[0]; reply[1] = 1;
        if (e->uid_mismatch(d + 1, (len - 1u) & 0xFFu) == 0 && d[0] == 0) *session = 1;
        else { *session = 0; reply[0] = 0xFF; }
        e->reply_buf(ch, CMD_S, reply, 2);
        return;
    }
    case CMD_U:
        *session = 0;
        if (e->uid_mismatch(d + 1, (len - 1u) & 0xFFu) != 0) return;
        if (d[0] == 1) { e->timer_start(CB_RELEASE_ALL, 0, 200, 0); e->timer_start(CB_RESTART, 0, 400, 0); }
        e->reply_u8(ch, CMD_U, 1);
        return;
    case CMD_W: {
        if (!*session || len != 1026u) return;
        uint32_t page = ((uint32_t)d[0] << 8) | d[1];
        uint32_t addr = (FLASH_PAGE0 + page) << 10;
        if (addr - 0x08001000u > 0x6F00u) return;                    /* original compares (addr - 0x08001000) <= 0x6F00 */
        const uint8_t *src = d + 2;
        uint8_t *buf = (uint8_t *)((uintptr_t)src & ~(uintptr_t)3u);   /* src rounded down to 4 bytes */
        if ((uintptr_t)src & 3u) e->copy(buf, src, 1024);
        for (uint32_t off = 0; off < 1024; off += 256) flash_write256(e, addr + off, buf + off);
        const uint8_t *fl = flash_at(addr);
        for (uint32_t i = 0; i < 1024; i += 4)
            if (*(const uint32_t *)(const void *)(fl + i) != *(const uint32_t *)(const void *)(buf + i)) { e->reply_u8(ch, CMD_W, 255); return; }
        page_send(e, ch, CMD_W, page, fl);
        return;
    }
    case CMD_R: {
        if (!*session || len != 16u) return;
        if (e->uid_mismatch(d + 2, 14) != 0) return;
        uint32_t page = ((uint32_t)d[0] << 8) | d[1];
        page_send(e, ch, CMD_R, page, flash_at((FLASH_PAGE0 + page) << 10));
        return;
    }
    case CMD_E:
        if (!*session || len != 15u || d[0] != 0) return;
        if (e->uid_mismatch(d + 1, 14) != 0) return;
        *session = 0;
        e->timer_start(CB_RELEASE_ALL, 0, 200, 0);
        e->timer_start(CB_PARK, 0, 400, 0);
        e->reply_buf(ch, CMD_E, 0, 0);
        return;
    default:
        return;
    }
}
