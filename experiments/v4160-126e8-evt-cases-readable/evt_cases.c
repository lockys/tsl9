/* Readable C for original v4.1.60 0x126E8 / 0x12712 / 0x1272A (image base 0x8000): three of the connection-event
 * dispatch (0x126A0) case bodies. Cases 0 and 1 are the connect/disconnect pair - both run conn_cleanup and set the
 * two flags (0x2000BFD8, 0x2000BFE0) to 1 / 0 respectively, then tail-call the scan / wrapper. Case 3 just tail-calls
 * the aggregate builder. Offline structural description only. */
#include <stdint.h>

typedef struct {
    void (*conn_cleanup)(void);          /* 0x10D60 */
    void (*table_scan)(void);            /* 0x10DCC */
    void (*wrapper_11252)(void);         /* 0x11252 */
    void (*aggregate_build)(void);       /* 0x110F8 */
} ec_env_t;

/* 0x126E8 (sub-type 0): */
void evt_case0(const ec_env_t *e, uint8_t *flag_bfd8, uint8_t *flag_bfe0) {
    e->conn_cleanup();
    *flag_bfd8 = 1;
    *flag_bfe0 = 1;
    e->table_scan();            /* tail call */
}

/* 0x12712 (sub-type 1): calls the wrapper, then falls through into case 3's aggregate-build tail. */
void evt_case1(const ec_env_t *e, uint8_t *flag_bfd8, uint8_t *flag_bfe0) {
    e->conn_cleanup();
    *flag_bfd8 = 0;
    *flag_bfe0 = 0;
    e->wrapper_11252();
    e->aggregate_build();       /* tail call (shared with case 3) */
}

/* 0x1272A (sub-type 3): */
void evt_case3(const ec_env_t *e) {
    e->aggregate_build();       /* tail call */
}
