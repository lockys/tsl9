/* Offline code-generation hypothesis, not firmware or an in-place replacement. */
typedef unsigned char byte;
typedef unsigned int word;
extern word p_e220(word, word, word);
extern word p_cc54(word);
extern word p_bce0(word);
extern word p_13c4e(word);
extern word p_a00c(word);
extern word p_f9ec(word);

word enclosing(byte *record, byte *mode, byte *gp_e4, byte *b)
{
    word n = record[5] >> 5;
    word a = n;
    if (*mode != n) {
        *mode = (byte)n;
        byte s = *gp_e4;
        if (((word)s - 1u & 255u) <= 3u) {
            if (n >= 1u && n <= 4u)
                a = p_e220(n + 62u, 1u, 0u);
        } else if (n == 1u) {
            a = p_cc54(1u);
            a = p_bce0(a);
        }
        *gp_e4 = *mode;
        (void)p_13c4e(a);
    }
    (void)p_a00c(record[7]);
    byte after = record[7];
    if (*b == after)
        return 0; /* abstract return; firmware return value is not established */
    *b = after;
    a = after;
    if (*mode == 4u)
        a = p_f9ec(a);
    return p_13c4e(a);
}
