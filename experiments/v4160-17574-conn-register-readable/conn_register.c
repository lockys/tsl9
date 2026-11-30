/* Readable C for original v4.1.60 0x17574..0x175E2 (image base 0x8000): registers a connection by recording config
 * into the state struct at RAM 0x2000C7A0 and notifying providers. It sets st[8]=50, st[9]=len+3, the word st[4]=extra,
 * copies `len` bytes of `src` to st[13] (+76 copy), then calls provider +512(conn), provider +88(st[0], 2, 320), and
 * provider +80(st[0], 1). Always returns 0. Offline structural description only. */
#include <stdint.h>

typedef struct {
    void *(*copy)(void *dst, const void *src, uint32_t n);  /* +76 */
    void (*prov512)(uint32_t conn);                         /* provider +512 */
    void (*prov88)(uint32_t a0, uint32_t a1, uint32_t a2);  /* provider +88 */
    void (*prov80)(uint32_t a0, uint32_t a1);               /* provider +80 */
} cr_env_t;

/* st points at RAM 0x2000C7A0 */
uint32_t conn_register_17574(const cr_env_t *e, uint32_t p0, uint32_t conn, uint32_t len,
                             const void *src, uint32_t extra, uint8_t *st) {
    (void)p0;
    st[8] = 50;
    st[9] = (uint8_t)(len + 3);
    st[4] = (uint8_t)extra; st[5] = (uint8_t)(extra >> 8);
    st[6] = (uint8_t)(extra >> 16); st[7] = (uint8_t)(extra >> 24);

    e->copy(st + 13, src, len);

    e->prov512(conn);
    e->prov88(st[0], 2, 320);
    e->prov80(st[0], 1);
    return 0;
}
