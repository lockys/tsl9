/* Standalone ABI probe, not an in-place continuation. */
typedef unsigned char byte;
extern void provider(byte value);
byte seam(const byte *input)
{
    provider(input[7]);
    return input[7];
}
