/* Readable C for the cmd>168 stage (0x140DC) of original v4.1.60 dispatcher 0x14056.
 * Offline structural description only. Slice 2 of the 0x14056 reconstruction.
 *
 * Reached from the entry classifier when cmd > 168. Handles commands 173 and 174; any other
 * value (169..172, 175..255) falls through to the jump-table dispatch stage 0x140BA.
 * Saved on entry: s1=a0, s0=a2, s2=a3. The epilogue 0x14098 restores and returns.
 *
 *   0x92F2(a2, a3&0xFF) : pre-check predicate (nonzero -> abort stage, just return)
 *   0x90B0(cb)          : scheduler cancel (callback 0x13F88 for both 173 and 174)
 *   0x81AA()            : condition predicate
 *   0x9EF0(0)           : config mutate
 *   0xE20C()            : periodic scheduler (174 only)
 *   0x13F66(a0,174,1)   : notify (174 only)
 *   0x1400C(a0,173)     : handler (173 only)
 *
 *   stage_140dc(cmd, a0, a2, a3):   // a0,a2,a3 = original args; s1=a0,s0=a2,s2=a3
 *     if (cmd != 173 && cmd != 174) goto 0x140BA;        // not handled here
 *     if (pre_92f2(a2, a3 & 0xFF)) return;
 *     sched_cancel_90b0(&0x13F88);
 *     if (cmd == 174) {
 *         if (cond_81aa()) { config_9ef0(0); periodic_e20c(); }
 *         notify_13f66(a0, 174, 1);
 *     } else { // 173
 *         if (cond_81aa()) config_9ef0(0);
 *         handler_1400c(a0, 173);
 *     }
 *     return;
 */
#include <stdint.h>

extern uint32_t pre_92f2(uint32_t a0, uint32_t a1);
extern void     sched_cancel_90b0(void (*cb)(void));
extern uint32_t cond_81aa(void);
extern void     config_9ef0(uint32_t v);
extern void     periodic_e20c(void);
extern void     notify_13f66(uint32_t a0, uint32_t a1, uint32_t a2);
extern void     handler_1400c(uint32_t a0, uint32_t a1);
extern void     cb_13f88(void);

/* Returns 1 if handled here, 0 if it must fall through to 0x140BA. */
int cmd_173_174_stage_140dc(uint32_t cmd, uint32_t a0, uint32_t a2, uint32_t a3) {
    if (cmd != 173u && cmd != 174u) {
        return 0;   /* fall through to 0x140BA */
    }
    if (pre_92f2(a2, a3 & 0xFFu)) {
        return 1;
    }
    sched_cancel_90b0(&cb_13f88);
    if (cmd == 174u) {
        if (cond_81aa()) {
            config_9ef0(0);
            periodic_e20c();
        }
        notify_13f66(a0, 174u, 1u);
    } else {
        if (cond_81aa()) {
            config_9ef0(0);
        }
        handler_1400c(a0, 173u);
    }
    return 1;
}
