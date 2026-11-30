/* Readable C for original v4.1.60 0xE220..0xEBAC (image base 0x8000): the input dispatcher
 * `input_dispatch(id, count, phase)`. `phase` (0..4) selects one of five handlers through the jump table at ROM 0x1A13C;
 * the handlers map (id, count) to event codes (0x167A6) and a few direct actions. The other four jump tables
 * (ROM 0x1A150, 0x1A1C8, 0x1A314, 0x1A33C) are written here as switch statements.
 * Offline structural description only. Callees are already-located functions of this image and are modelled as an
 * address-indexed call so that the original order stays explicit. */
#include <stdint.h>

typedef struct {
    uint32_t (*call)(uint32_t addr, uint32_t a0, uint32_t a1, uint32_t a2);   /* jal/tail to `addr`, returns a0 */
    void     (*event)(uint32_t code);                                         /* 0x167A6 */
    void     (*timer_start)(uint32_t cb, uint32_t repeat, uint32_t interval, uint32_t arg); /* 0x9124 */
} id_env_t;

typedef struct {
    uint8_t  flag_8202;     /* GP+262: result of 0x8202() latched at phase 0 */
    uint8_t  latch_263;     /* GP+263 */
    uint8_t  state_d052;    /* GP+267: result of 0xD052() latched at phase 0 for ids 60,61,63,64,65 */
    uint8_t  busy_268;      /* GP+268 */
    uint8_t  alt_a;         /* GP+269: 0xB664() was true at phase 0 */
    uint8_t  alt_b;         /* GP+270: 0xB6A8() was true at phase 0 */
    uint8_t  mode_354;      /* GP+354 (read only) */
    uint8_t  kind_357;      /* GP+357 (read only) */
    const uint8_t *cfg;     /* *(GP+84) (read only) */
} id_state_t;

#define CALL0(a)          e->call((a), 0, 0, 0)
#define CALL1(a, x)       e->call((a), (x), 0, 0)

/* ---- phase 0 (0xE246) ---------------------------------------------------------------------------------------------- */

/* ROM 0x1A150 (ids 43..72), only reached when 0xB664() is true and count == 1 */
static void p0_alt_a(const id_env_t *e, uint8_t id) {
    switch (id) {
    case 43: CALL1(0x180F0, 8); break;
    case 44: CALL1(0x180F0, 4); break;
    case 45: CALL1(0x180F0, 0x800); break;
    case 46: CALL1(0x180F0, 0x400); break;
    case 47: CALL1(0x180F0, 0x8000); break;
    case 48: CALL1(0x180F0, 0x4000); break;
    case 49: CALL1(0x180F0, 0x40); break;
    case 50: CALL1(0x180F0, 0x80); break;
    case 55: e->event(42); e->timer_start(0xFE08u, 0, 500, 0); break;
    case 71: e->event(40); break;
    case 72: e->event(41); break;
    default: break;
    }
}

/* 0xE290: 0xB6A8() true */
static void p0_alt_b(const id_env_t *e, uint8_t id) {
    switch (id) {
    case 1:  CALL1(0x101DE, 2); break;
    case 3:  CALL1(0x101DE, 3); break;
    case 8: case 68: CALL1(0x101DE, 1); break;
    case 56: CALL1(0x101DE, 0); break;
    case 19: e->event(50); break;
    case 20: e->event(51); break;
    case 21: e->event(52); break;
    case 22: e->event(53); break;
    case 23: e->event(54); break;
    case 24: e->event(55); break;
    case 25: e->event(56); break;
    case 26: e->event(57); break;
    case 35: CALL1(0x180F0, 2); break;
    case 36: CALL1(0x180F0, 1); break;
    case 37: CALL1(0x180F0, 0x200); break;
    case 38: CALL1(0x180F0, 0x100); break;
    case 39: CALL1(0x180F0, 0x2000); break;
    case 40: CALL1(0x180F0, 0x1000); break;
    case 41: CALL1(0x180F0, 0x10); break;
    case 42: CALL1(0x180F0, 0x20); break;
    default: break;
    }
}

/* ids 9..12: event only when flag_8202 == 0 and 0xB664() is (still) false */
static void p0_guarded_event(const id_env_t *e, const id_state_t *s, uint32_t code) {
    if (s->flag_8202) return;
    if (CALL0(0xB664)) return;
    e->event(code);
}

/* 0xE432: 0xB6A8() false */
static void p0_normal(const id_env_t *e, id_state_t *s, uint8_t id, uint8_t count) {
    switch (id) {
    case 8: case 68: {
        uint8_t v = 1;
        if (!CALL0(0xCD44)) v = CALL0(0xA9E8) != 0;
        s->busy_268 = v;
        CALL0(0xCCC2);
        break;
    }
    case 9:  p0_guarded_event(e, s, 4); break;
    case 10: p0_guarded_event(e, s, 19); break;
    case 11: p0_guarded_event(e, s, 5); break;
    case 12: p0_guarded_event(e, s, 18); break;
    case 56: CALL0(0xC364); break;
    case 61: if ((uint8_t)(count - 1u) <= 1u) CALL1(0xAC78, 2); break;
    case 69: CALL0(0xCCF6); break;
    default: break;
    }
}

static void phase0(const id_env_t *e, id_state_t *s, uint8_t id, uint8_t count) {
    int stop_group;

    s->flag_8202 = (uint8_t)CALL0(0x8202);
    if (CALL0(0xB664)) {
        s->alt_a = 1;
        if (count == 1) p0_alt_a(e, id);
    }
    if (CALL0(0xB6A8)) {
        s->alt_b = 1;
        p0_alt_b(e, id);
    } else {
        p0_normal(e, s, id, count);
    }

    /* 0xE2BC */
    stop_group = 0;
    if (id == 60 || id == 61 || id == 63 || id == 64 || id == 65) s->state_d052 = (uint8_t)CALL0(0xD052);
    else if (id >= 35 && id <= 50) CALL1(0x18430, 3);
    else if (id == 76) { e->event(90); stop_group = 1; }

    /* 0xE50E */
    if (id == 13 || id == 58 || id == 59 || id == 63 || id == 76) stop_group = 1;
    if (stop_group) { CALL1(0xADB8, 0); CALL0(0xA6AA); CALL0(0xAAA0); }

    /* 0xE532 */
    switch (id) {
    case 64:
        s->latch_263 = 1;
        CALL1(0xBD00, 1);
        CALL1(0xDA36, 1);
        e->event(111);
        break;
    case 63: case 65: case 66:
        if (s->latch_263) { s->latch_263 = 0; CALL1(0xBD00, 0); }
        CALL1(0xDA36, 0);
        e->event(id == 65 ? 112u : id == 66 ? 113u : 110u);
        break;
    case 77: e->event(91); break;
    case 78: e->event(100); break;
    case 79: e->event(98u + (s->flag_8202 != 0)); e->event(101); break;
    default: break;
    }

    /* 0xE546 */
    if (s->cfg[0] & 0x10) {
        if (id == 63) { CALL1(0xD668, 1); return; }             /* tail call */
        if (id >= 64 && id <= 66) CALL1(0xD668, 0);
    }
    /* 0xE568 */
    if ((id >= 1 && id <= 16) || id == 60 || id == 61 || id == 68 || id == 69) CALL0(0x171DE);   /* tail call */
}

/* ---- phase 2 (0xE67E) ---------------------------------------------------------------------------------------------- */

/* count == 1 */
static void p2_count1(const id_env_t *e, const id_state_t *s, uint8_t id) {
    switch (id) {
    case 8:
        CALL0(0xCCC2);
        if ((s->cfg[6] & 0x40) && !s->busy_268) CALL0(0xCC60);
        e->event(76);
        break;
    case 68:
        if ((s->cfg[6] & 0x40) && !s->busy_268) CALL0(0xCC60);
        e->event(70);
        break;
    case 14: e->event(26); break;
    case 15: e->event(21); break;
    case 51: e->event(180); break;
    case 52: e->event(184); break;
    case 53: e->event(188); break;
    case 54: e->event(192); break;
    case 56: e->event(60); break;
    default: break;
    }
}

/* count == 2: ROM 0x1A1C8 (ids 5..87) */
static void p2_count2(const id_env_t *e, uint8_t id) {
    switch (id) {
    case 5:  e->event(2); break;
    case 8:  e->event(77); break;
    case 13: e->event(3); CALL1(0xAC78, 1); break;
    case 14: e->event(27); break;
    case 15: e->event(22); break;
    case 19: e->event(38); break;
    case 21: e->event(39); break;
    case 23: e->event(58); break;
    case 25: e->event(59); break;
    case 27: e->event(30); break;
    case 28: e->event(31); break;
    case 29: e->event(32); break;
    case 30: e->event(33); break;
    case 31: e->event(200); break;
    case 32: e->event(201); break;
    case 33: e->event(202); break;
    case 34: e->event(203); break;
    case 51: e->event(181); break;
    case 52: e->event(185); break;
    case 53: e->event(189); break;
    case 54: e->event(193); break;
    case 56: e->event(61); break;
    case 68: e->event(71); break;
    case 71: e->event(9); break;
    case 72: e->event(8); break;
    case 73: e->event(7); break;
    case 74: e->event(6); break;
    case 87: e->call(0x17344, (uint8_t)(CALL0(0x8440) ^ 1u), 1, 0); break;      /* toggle */
    default: break;
    }
}

/* count == 3 */
static void p2_count3(const id_env_t *e, uint8_t id) {
    switch (id) {
    case 8:  e->event(78); break;
    case 14: e->event(28); break;
    case 15: e->event(23); break;
    case 19: e->event(66); break;
    case 21: e->event(67); break;
    case 23: e->event(68); break;
    case 25: e->event(69); break;
    case 56: e->event(62); break;
    case 68: e->event(72); break;
    default: break;
    }
}

static void phase2(const id_env_t *e, id_state_t *s, uint8_t id, uint8_t count) {
    if (!s->mode_354) {
        if ((id == 60 || id == 61) && (count == 1 || count == 2)
            && CALL0(0xD052) == 4u && s->state_d052 == 4 && !CALL0(0xD662)
            && ((uint8_t)(s->kind_357 - 1u) > 1u || CALL0(0x10402))) {
            CALL1(0xADB8, 1);
            if ((s->cfg[7] & 8) && CALL0(0xABFC)) e->call(0xD05C, 3, 1, 0);
        }
    } else if ((s->cfg[7] & 8) && id == 13 && count == 1 && CALL0(0xABFC) && !s->flag_8202) {
        CALL1(0xAB02, 0);
    }

    /* 0xE6F4 */
    if (!CALL0(0xB6A8) && !s->alt_b) {
        if (count == 1) p2_count1(e, s, id);
        else if (count == 2) p2_count2(e, id);
        else if (count == 3) p2_count3(e, id);
    }
    s->alt_a = 0;
    s->alt_b = 0;
}

/* ---- phase 3 (0xE94C) ---------------------------------------------------------------------------------------------- */

/* count == 1 (0xE976) */
static void p3_count1(const id_env_t *e, uint8_t id) {
    switch (id) {
    case 8:  CALL0(0xCCF6); break;
    case 14: e->event(29); break;
    case 15: e->event(24); break;
    case 51: e->event(182); break;
    case 52: e->event(186); break;
    case 53: e->event(190); break;
    case 54: e->event(194); break;
    case 55: e->event(20); break;
    case 56: e->event(63); break;
    case 68: e->event(73); break;
    case 71: e->event(10); break;
    case 72: e->event(12); break;
    case 73: e->event(14); break;
    case 74: e->event(16); break;
    default: break;
    }
}

/* count == 2: ROM 0x1A33C (ids 14..74) */
static void p3_count2(const id_env_t *e, uint8_t id) {
    switch (id) {
    case 14: e->event(79); break;
    case 15: e->event(25); break;
    case 27: e->event(34); break;
    case 28: e->event(35); break;
    case 29: e->event(36); break;
    case 30: e->event(37); break;
    case 31: e->event(204); break;
    case 32: e->event(205); break;
    case 33: e->event(206); break;
    case 34: e->event(207); break;
    case 51: e->event(183); break;
    case 52: e->event(187); break;
    case 53: e->event(191); break;
    case 54: e->event(195); break;
    case 56: e->event(65); break;
    case 68: e->event(75); break;
    case 71: e->event(11); break;
    case 72: e->event(13); break;
    case 73: e->event(15); break;
    case 74: e->event(17); break;
    default: break;
    }
}

static void phase3(const id_env_t *e, id_state_t *s, uint8_t id, uint8_t count) {
    if (!CALL0(0xB664) && !s->alt_a) {
        switch (count) {                                    /* ROM 0x1A314 (count 1..10) */
        case 1: p3_count1(e, id); break;
        case 2: p3_count2(e, id); break;
        case 4:
            if (id == 2) { CALL0(0x1316A); CALL0(0x12E86); CALL0(0x12F18); e->call(0x94EE, 0x954E, 0x99E8, 100); }
            break;
        case 6:
            if (id == 2) e->call(0x94EE, 0x95BC, 0x99E8, 1000);
            break;
        case 10:
            if (id == 2) { CALL0(0x9334); CALL0(0x9EF0); CALL1(0x96A2, 0); }
            break;
        default: break;
        }
    }
    /* 0xE99A */
    s->alt_a = 0;
    s->alt_b = 0;
    if (id == 60 || id == 61) { CALL0(0x171DE); CALL0(0x9FC8); }   /* second one is a tail call */
}

/* ---- phase 4 (0xEB4C) ---------------------------------------------------------------------------------------------- */

static void phase4(const id_env_t *e, uint8_t id) {
    CALL1(0x155D0, 255);
    if (id == 56) { CALL0(0xC364); e->event(64); }
    else if (id == 68) { CALL0(0xCCC2); e->event(74); }
    else if (id == 55) e->timer_start(0xFE08u, 0, 200, 0);
}

/* 0xE220 */
void input_dispatch(const id_env_t *e, id_state_t *s, uint8_t id, uint8_t count, uint32_t phase) {
    switch (phase) {                                        /* ROM 0x1A13C */
    case 0: phase0(e, s, id, count); break;
    case 1: CALL1(0x155D0, 255); break;                     /* 0xEB3A, tail call */
    case 2: phase2(e, s, id, count); break;
    case 3: phase3(e, s, id, count); break;
    case 4: phase4(e, id); break;
    default: break;
    }
}
