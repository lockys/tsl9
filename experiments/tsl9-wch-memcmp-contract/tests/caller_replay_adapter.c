/* Host-only adapter for the existing conditional model. */
#include "memcmp_contract.h"
#include <string.h>
#ifdef _WIN32
#define EXPORT __declspec(dllexport)
#else
#define EXPORT
#endif

EXPORT void loader_init(mc_model *model, const mc_backend *backend, unsigned profile)
{
    mc_init(model, backend, profile);
}
EXPORT mc_flow loader_compare(mc_model *model, uint32_t left, uint32_t right, uint32_t length)
{
    return mc_compare(model, left, right, length);
}

typedef struct {
    unsigned char left[21], right[21];
    mc_request trace[64];
    unsigned count;
    uint32_t mmio;
} context;
typedef struct {
    mc_request trace[64];
    unsigned count, flow, known, restored;
    uint32_t value, mmio;
} result;
static int invoke(void *opaque, const mc_request *r, uint32_t *out)
{
    context *c = (context *)opaque;
    if (c->count >= 64) return 0;
    c->trace[c->count++] = *r;
    if (r->kind == MC_READ32) *out = c->mmio;
    else if (r->kind == MC_WRITE32) c->mmio = r->value;
    else if (r->kind == MC_READ8) {
        if (r->pc == 0x20000474 && r->address >= 0x1000 && r->address < 0x1015)
            *out = c->left[r->address - 0x1000];
        else if (r->pc == 0x20000478 && r->address >= 0x2000 && r->address < 0x2015)
            *out = c->right[r->address - 0x2000];
        else return 0;
    } else if (r->kind != MC_FENCE_I) return 0;
    return 1;
}
EXPORT void replay(const unsigned char *left, const unsigned char *right, int null_left,
                   unsigned profile, unsigned budget, result *out)
{
    context c; mc_model model; mc_backend backend;
    memset(&c, 0, sizeof(c)); memset(out, 0, sizeof(*out));
    memcpy(c.left, left, 21); memcpy(c.right, right, 21);
    c.mmio = 0xfedcba98u; backend.context = &c; backend.invoke = invoke;
    mc_init(&model, &backend, profile); model.max_operations = budget;
    out->flow = mc_compare(&model, null_left ? 0 : 0x1000, 0x2000, 21);
    out->known = model.return_known; out->restored = model.restored;
    out->value = model.return_value; out->mmio = c.mmio; out->count = c.count;
    memcpy(out->trace, c.trace, sizeof(c.trace));
}
