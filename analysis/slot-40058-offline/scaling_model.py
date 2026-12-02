"""Offline arithmetic transcription, V1.31 candidate only; not target emulation."""
MASK = 0xffffffff


def app_d(s0, r, enabled):
    """S0 is the post-remap APP nibble; R is the slot 40038 return."""
    if not (0 <= s0 <= 14 and 0 <= r <= MASK and enabled in (0, 1)):
        raise ValueError('outside APP input domain')
    if s0 <= 1:
        base, divisor = 2000, 1001
    elif s0 == 2:
        base, divisor = 3000, 2001
    else:
        base, divisor = 5000 * (s0 - 2), 5001
    return (((base + (r % divisor if enabled else 0)) * 1000) & MASK) // 625


def helper_args(d, scale):
    """Register pair at either 6df1a call, not the helper's result."""
    if not (0 <= d <= MASK and 0 <= scale <= 0xffff):
        raise ValueError('invalid register width')
    product = d * scale
    lo = product & MASK
    hi = product >> 32
    rounded_lo = (lo + 800) & MASK
    rounded_hi = (hi + (rounded_lo < lo)) & MASK
    return rounded_lo, rounded_hi, 1600, 0


def scaled_quotient(d, scale):
    """Conditional V1.31 candidate, denominator fixed to 1600; low return word."""
    lo, hi, _, _ = helper_args(d, scale)
    return (((hi << 32) | lo) // 1600) & MASK


def bound_accept(modulus, helper_a0):
    if not (0 <= modulus <= MASK and 0 <= helper_a0 <= MASK):
        raise ValueError('invalid word')
    return helper_a0 <= ((modulus - 30000000) & MASK)


def deadline(clock, helper_a0, modulus):
    """437ee..43800: single conditional subtraction, not general modulo."""
    if not all(0 <= x <= MASK for x in (clock, helper_a0, modulus)):
        raise ValueError('invalid word')
    total = (clock + helper_a0) & MASK
    return (total - modulus) & MASK if total < helper_a0 or total >= modulus else total
