#include "model.h"
#include <stdio.h>
#include <string.h>

static int prefix_unchanged(const uint8_t input[6])
{
    static const uint8_t zero[5] = {0};
    return memcmp(input, zero, sizeof zero) == 0;
}

static int check(cf96_result r, cf96_edge edge, unsigned value, unsigned actual, unsigned expected)
{
    if (r.edge != edge || r.value != value || actual != expected) {
        fprintf(stderr, "FAIL edge=%d/%d value=%u/%u byte=%u/%u\n",
                (int)r.edge, (int)edge, (unsigned)r.value, value, actual, expected);
        return 0;
    }
    return 1;
}

int main(void)
{
    unsigned b, m, s;
    unsigned long count = 0;
    unsigned matrix_edges[6][6] = {{0}};
    uint8_t input[6] = {0};

    /* A fixed witness distinguishes the expected stale-read mutation. */
    {
        uint8_t witness_input[6] = {0, 0, 0, 0, 0, 32};
        uint8_t shared = 0;
        cf96_result r = cf96_prefix(witness_input, &shared, &shared);
        if (r.edge == CF96_OUT_OF_RANGE_D030 && r.value == 1 && shared == 1 &&
            witness_input[5] == 32 && prefix_unchanged(witness_input)) {
            fprintf(stderr, "STALE_GP_WITNESS: expected in-range, observed out-of-range after store\n");
            return 43;
        }
        if (!check(r, CF96_IN_RANGE_CFC8, 1, shared, 1) ||
            witness_input[5] != 32 || !prefix_unchanged(witness_input)) return 42;
    }

    /* Every input byte, initial mode byte and gp byte, disjoint. */
    for (b = 0; b < 256; ++b) for (m = 0; m < 256; ++m)
        for (s = 0; s < 256; ++s) {
            uint8_t mode = (uint8_t)m, gp = (uint8_t)s;
            unsigned n = b >> 5;
            cf96_edge e = m == n ? CF96_EQUAL_CFF4 :
                (s >= 1 && s <= 4 ? CF96_IN_RANGE_CFC8 : CF96_OUT_OF_RANGE_D030);
            cf96_result r;
            input[5] = (uint8_t)b;
            r = cf96_prefix(input, &mode, &gp);
            if (!check(r, e, n, mode, n) || gp != s || input[5] != b || !prefix_unchanged(input)) return 42;
            ++count;
        }

    /* mode and gp+e4 alias: branch sees n, not the previous mode. */
    for (b = 0; b < 256; ++b) for (m = 0; m < 256; ++m) {
        uint8_t shared = (uint8_t)m;
        unsigned n = b >> 5;
        cf96_edge e = m == n ? CF96_EQUAL_CFF4 :
            (n >= 1 && n <= 4 ? CF96_IN_RANGE_CFC8 : CF96_OUT_OF_RANGE_D030);
        cf96_result r;
        input[5] = (uint8_t)b;
        r = cf96_prefix(input, &shared, &shared);
        if (!check(r, e, n, shared, n) || input[5] != b || !prefix_unchanged(input)) return 42;
        ++count;
    }

    /* mode aliases input[5], with a separate gp byte. */
    for (b = 0; b < 256; ++b) for (s = 0; s < 256; ++s) {
        uint8_t gp = (uint8_t)s;
        unsigned n = b >> 5;
        cf96_edge e = b == n ? CF96_EQUAL_CFF4 :
            (s >= 1 && s <= 4 ? CF96_IN_RANGE_CFC8 : CF96_OUT_OF_RANGE_D030);
        cf96_result r;
        input[5] = (uint8_t)b;
        r = cf96_prefix(input, &input[5], &gp);
        if (!check(r, e, n, input[5], n) || gp != s || !prefix_unchanged(input)) return 42;
        ++count;
    }

    /* gp+e4 aliases input[5], with a separate mode byte. */
    for (b = 0; b < 256; ++b) for (m = 0; m < 256; ++m) {
        uint8_t mode = (uint8_t)m;
        unsigned n = b >> 5;
        cf96_edge e = m == n ? CF96_EQUAL_CFF4 :
            (b >= 1 && b <= 4 ? CF96_IN_RANGE_CFC8 : CF96_OUT_OF_RANGE_D030);
        cf96_result r;
        input[5] = (uint8_t)b;
        r = cf96_prefix(input, &mode, &input[5]);
        if (!check(r, e, n, mode, n) || input[5] != b || !prefix_unchanged(input)) return 42;
        ++count;
    }

    /* input[5], mode and gp all alias. */
    for (b = 0; b < 256; ++b) {
        unsigned n = b >> 5;
        cf96_edge e = b == n ? CF96_EQUAL_CFF4 :
            (n >= 1 && n <= 4 ? CF96_IN_RANGE_CFC8 : CF96_OUT_OF_RANGE_D030);
        cf96_result r;
        input[5] = (uint8_t)b;
        r = cf96_prefix(input, &input[5], &input[5]);
        if (!check(r, e, n, input[5], n) || !prefix_unchanged(input)) return 42;
        ++count;
    }

    /* A null gp pointer is valid for the model only on equality. */
    for (b = 0; b < 256; ++b) {
        uint8_t mode = (uint8_t)(b >> 5);
        cf96_result r;
        input[5] = (uint8_t)b;
        r = cf96_prefix(input, &mode, NULL);
        if (!check(r, CF96_EQUAL_CFF4, b >> 5, mode, b >> 5) || input[5] != b || !prefix_unchanged(input)) return 42;
        ++count;
    }
    /* Each earlier input byte aliases mode, gp, or both; check all six bytes. */
    for (unsigned i = 0; i < 5; ++i) for (unsigned kind = 0; kind < 3; ++kind)
        for (b = 0; b < 256; ++b) for (m = 0; m < 8; ++m) {
            uint8_t actual[6] = {11, 22, 33, 44, 55, (uint8_t)b};
            uint8_t expected[6];
            uint8_t separate_mode = (uint8_t)m, separate_gp = 3;
            uint8_t *mode = kind == 1 ? &separate_mode : &actual[i];
            uint8_t *gp = kind == 0 ? &separate_gp : &actual[i];
            unsigned n = b >> 5;
            unsigned old_mode = *mode;
            unsigned gp_after = kind == 2 && old_mode != n ? n : *gp;
            cf96_edge e = old_mode == n ? CF96_EQUAL_CFF4 :
                (gp_after >= 1 && gp_after <= 4 ? CF96_IN_RANGE_CFC8 : CF96_OUT_OF_RANGE_D030);
            cf96_result r;
            memcpy(expected, actual, sizeof expected);
            if (kind != 1 && old_mode != n) expected[i] = (uint8_t)n;
            r = cf96_prefix(actual, mode, gp);
            if (r.edge != e || r.value != n || memcmp(actual, expected, sizeof actual) != 0 ||
                separate_mode != (kind == 1 ? n : m) || separate_gp != 3) return 42;
            ++count;
        }
    /* Both pointers can designate distinct bytes of the input object. */
    for (unsigned mi = 0; mi < 6; ++mi) for (unsigned gi = 0; gi < 6; ++gi)
        for (unsigned group = 0; group < 8; ++group) for (unsigned v = 0; v < 8; ++v)
        for (unsigned variant = 0; variant < 2; ++variant)
        for (unsigned low_case = 0; low_case < 6; ++low_case) {
            uint8_t actual[6], expected[6];
            unsigned n = group, initial_mode, gp_after;
            cf96_edge edge;
            cf96_result r;
            for (unsigned j = 0; j < 5; ++j)
                actual[j] = (uint8_t)(variant ? (v + j + 1u) & 7u : v);
            if (variant && mi < 5) actual[mi] = (uint8_t)v;
            if (variant && gi < 5 && gi != mi) actual[gi] = (uint8_t)((v + 3u) & 7u);
            actual[5] = (uint8_t)(group * 32u + (low_case == 5 ? 31u : low_case));
            memcpy(expected, actual, sizeof expected);
            initial_mode = expected[mi];
            if (initial_mode != n) expected[mi] = (uint8_t)n;
            gp_after = expected[gi];
            edge = initial_mode == n ? CF96_EQUAL_CFF4 :
                (gp_after >= 1 && gp_after <= 4 ? CF96_IN_RANGE_CFC8 : CF96_OUT_OF_RANGE_D030);
            r = cf96_prefix(actual, &actual[mi], &actual[gi]);
            if (r.edge != edge || r.value != n || memcmp(actual, expected, sizeof actual) != 0) {
                fprintf(stderr, "alias matrix: mode=%u gp=%u group=%u v=%u variant=%u low_case=%u edge=%d/%d value=%u/%u\n",
                        mi, gi, group, v, variant, low_case, (int)r.edge, (int)edge, r.value, n);
                for (unsigned j = 0; j < 6; ++j)
                    fprintf(stderr, "  input[%u]=%u expected=%u\n", j, actual[j], expected[j]);
                return 42;
            }
            if (edge == CF96_EQUAL_CFF4) matrix_edges[mi][gi] |= 1u;
            else if (edge == CF96_IN_RANGE_CFC8) matrix_edges[mi][gi] |= 2u;
            else if (edge == CF96_OUT_OF_RANGE_D030) matrix_edges[mi][gi] |= 4u;
            ++count;
        }
    for (unsigned mi = 0; mi < 6; ++mi) for (unsigned gi = 0; gi < 6; ++gi) {
        if (matrix_edges[mi][gi] != 7u) {
            fprintf(stderr, "alias matrix coverage: mode=%u gp=%u edges=%u expected=7\n",
                    mi, gi, matrix_edges[mi][gi]);
            return 42;
        }
    }
    printf("PASS: %lu host cases; all 36 alias offset pairs cover three modeled edges\n", count);
    return 0;
}
