/* Readable C for original v4.1.60 0x9958..0x9B4E (image base 0x8000): peripheral bring-up helpers.
 * Register addresses are the literal constants of the BIN; names are descriptive guesses. All callees are ROM/BIN
 * routines modelled as callbacks (not executed). */
#include <stdint.h>

#define TIMER_BASE   0x40000400u   /* 16-bit timer block (see tone_isr.c) */
#define PERIPH_CTRL  0x40010004u
#define GPIO_PORT    0x40011000u
#define LED_SET      0x40010810u   /* GPIO_PORT-2032 */
#define LED_CLR      0x40010814u   /* GPIO_PORT-2028 */
#define LED_TOGGLE   0x4001080Cu   /* GPIO_PORT-2036 (read-modify-write) */

typedef struct {
    void (*fill)(void *dst, uint32_t v, uint32_t len);   /* *(0x40048) */
    void (*gpio_init)(uint32_t port, const void *cfg);   /* 0x18F88 */
    void (*hw_stop)(void);                               /* 0x93EE */
    void (*r19142)(uint32_t a, uint32_t b);
    void (*r19124)(uint32_t a, uint32_t b);
    void (*r1917e)(uint32_t a, uint32_t b);
    void (*r19160)(uint32_t a, uint32_t b);
    void (*r16e0c)(uint32_t a);
    void (*cancel_timer)(uint32_t cb);                   /* 0x90B0 */
} hw_env_t;

typedef struct { volatile uint16_t u16[0x30]; } timer_regs_t;      /* index = byte offset / 2 from 0x40000400 */
#define T(r) ((r) / 2u)

/* 0x9A24 */
typedef struct { uint16_t pins; uint16_t zero; uint32_t mode; uint32_t speed; } gpio_cfg_t;
void gpio_setup(const hw_env_t *e, uint32_t port, uint16_t pins, uint32_t speed) {
    gpio_cfg_t c = { pins, 0, 3u, speed };
    e->gpio_init(port, &c);
}

/* 0x9958: clear the 20-byte tone state, enable a clock bit, set up the output pin, program the period from the system
 * clock (gp108 / 1 MHz - 1), configure PWM mode bits, then fall into hw_stop. */
void tone_hw_init(const hw_env_t *e, void *state20, volatile uint32_t *periph_ctrl, timer_regs_t *t, uint32_t sysclk) {
    e->fill(state20, 0, 20);
    *periph_ctrl |= 0xC00u;
    gpio_setup(e, GPIO_PORT, 256, 24);
    t->u16[T(0x28)] = (uint16_t)(sysclk / 1000000u - 1u);
    t->u16[T(0x1C)] |= 96u;
    t->u16[T(0x20)] |= 256u;
    t->u16[T(0x10)] = (uint16_t)(t->u16[T(0x10)] & ~1u);
    t->u16[T(0x0C)] |= 1u;
    e->hw_stop();
}

/* 0x99E8: pulse an output twice, call 0x16E0C(1), 0x16E0C(2), disable interrupts and park (write 0xBEEF0080 to 0xE000E048). */
void system_park(const hw_env_t *e, uint32_t *csr_0x800, volatile uint32_t *pfic_48) {
    e->r1917e(0x2000000u, 1); e->r1917e(0x2000000u, 0);
    e->r16e0c(1); e->r16e0c(2);
    *csr_0x800 &= ~136u;
    *pfic_48 = 0xBEEF0080u;
    for (;;) { }
}

/* 0x9A42: pin/IRQ setup. Interrupt-controller writes (0xE000E000 block): 0x42D=0, 0x104<-0x2000, 0x424=32, 0x104<-0x10, 0x427=48, 0x104<-0x80. */
typedef struct { uint32_t csr_0x800; uint8_t pfic_42d, pfic_424, pfic_427; uint32_t pfic_104[3]; } irq_trace_t;
void irq_setup(const hw_env_t *e, irq_trace_t *t) {
    t->csr_0x800 &= ~136u;
    e->r19142(0x2020006u, 1);
    e->r19124(0x101Du, 1);
    e->r1917e(0x2020006u, 1); e->r1917e(0x2020006u, 0);
    e->r19160(0x101Du, 1);   e->r19160(0x101Du, 0);
    t->pfic_42d = 0;     t->pfic_104[0] = 0x2000u;
    t->pfic_424 = 32;    t->pfic_104[1] = 16u;
    t->pfic_427 = 48;    t->pfic_104[2] = 128u;
    t->csr_0x800 |= 136u;
}

/* LED output helpers; `manual` = byte @GP+168 (1 = forced on by the application). */
typedef struct { uint8_t manual; volatile uint32_t set, clr, toggle; } led_t;
void led_force_on(const hw_env_t *e, led_t *l) { (void)e; l->manual = 1; l->clr = 2; }        /* 0x9AD2 */
void led_off(led_t *l) { l->clr = 2; }                                                          /* 0x9AE4 */
void led_set_if_auto(led_t *l) { if (!l->manual) l->set = 2; }                                  /* 0x9AF0 */
void led_mode(const hw_env_t *e, led_t *l, uint8_t on, uint32_t force_cb) {                     /* 0x9B02 */
    e->cancel_timer(force_cb);
    l->manual = on;
    if (on) { l->clr = 2; return; }
    led_set_if_auto(l);
}
void led_toggle(led_t *l) { if (!l->manual) l->toggle ^= 2; }                                   /* 0x9B36 */
