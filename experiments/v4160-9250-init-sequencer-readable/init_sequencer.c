/* Readable C for original v4.1.60 function at 0x9250..0x928C (image base 0x8000).
 * The master init sequencer: it calls each subsystem initializer in a fixed order and then
 * tail-calls the final stage 0x17BF6. Offline structural description only.
 */
#include <stdint.h>

/* each is a subsystem init entry point (names are image offsets) */
extern void sub_18834(void);
extern void sub_9a42(void);
extern void delay_calibrate_1973c(void);  /* 0x1973C (reconstructed separately) */
extern void sub_9f4c(void);
extern void sub_131c2(void);
extern void ble_init_8e88(void);           /* 0x8E88 */
extern void sub_9b4e(void);
extern void sub_9958(void);
extern void sub_9f12(void);
extern void sub_12d92(void);
extern void sub_14c8a(void);
extern void sub_154a6(void);
extern void sub_17040(void);
extern void sub_173a2(void);
extern void final_stage_17bf6(void);       /* tail call */

void init_sequencer_9250(void) {
    sub_18834();
    sub_9a42();
    delay_calibrate_1973c();
    sub_9f4c();
    sub_131c2();
    ble_init_8e88();
    sub_9b4e();
    sub_9958();
    sub_9f12();
    sub_12d92();
    sub_14c8a();
    sub_154a6();
    sub_17040();
    sub_173a2();
    final_stage_17bf6();   /* tail */
}
