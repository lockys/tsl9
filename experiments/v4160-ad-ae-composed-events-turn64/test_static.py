"""Local closed-token regression guard; not a binary or semantic proof."""
import hashlib
from pathlib import Path
import re
import unittest
from unittest import mock


CANDIDATE = Path(__file__).with_name("candidate.c")
SELF_SHA256 = "b9df6458d635a1090c5153c7b0a27695c5403e8dfd59e218803f508e6fc27ba8"

# Fixed independently of the runtime input. This is a snapshot, not BIN evidence.
EXPECTED = r"""
#include <stdint.h>
typedef struct { uint32_t known, value; } word;
typedef struct { uint32_t target, resume; word a0, a1, a2, a3; } event;
typedef struct { uint32_t phase, command, entry_a0, a2, a3; } state;
enum { READY, WAIT_92F2, READY_90B0, WAIT_90B0, READY_81AA,
       WAIT_81AA, READY_9EF0, WAIT_9EF0, READY_E20C, WAIT_E20C,
       READY_FINAL, WAIT_FINAL, DONE };
enum { REJECT, CALL, EXIT };
void begin(state *s, uint32_t a0, uint32_t a1, uint32_t a2, uint32_t a3)
{
    s->phase = READY; s->command = a1; s->entry_a0 = a0;
    s->a2 = a2; s->a3 = a3;
}
uint32_t request(state *s, event *e, uint32_t *exit_pc)
{
    event empty = { 0u, 0u, {0u, 0u}, {0u, 0u}, {0u, 0u}, {0u, 0u} };
    *e = empty; *exit_pc = 0u;
    if (s->phase == READY) {
        if (s->command != UINT32_C(0xad) && s->command != UINT32_C(0xae)) {
            s->phase = DONE; *exit_pc = UINT32_C(0x140ba); return EXIT;
        }
        e->target = UINT32_C(0x92f2);
        e->resume = s->command == UINT32_C(0xad) ? UINT32_C(0x14184) : UINT32_C(0x140f6);
        e->a0.known = 1u; e->a0.value = s->a2;
        e->a1.known = 1u; e->a1.value = s->a3 & UINT32_C(0xff);
        s->phase = WAIT_92F2;
    } else if (s->phase == READY_90B0) {
        e->target = UINT32_C(0x90b0);
        e->resume = s->command == UINT32_C(0xad) ? UINT32_C(0x14194) : UINT32_C(0x14104);
        e->a0.known = 1u; e->a0.value = UINT32_C(0x13f88);
        s->phase = WAIT_90B0;
    } else if (s->phase == READY_81AA) {
        e->target = UINT32_C(0x81aa);
        e->resume = s->command == UINT32_C(0xad) ? UINT32_C(0x14198) : UINT32_C(0x14108);
        s->phase = WAIT_81AA;
    } else if (s->phase == READY_9EF0) {
        e->target = UINT32_C(0x9ef0);
        e->resume = s->command == UINT32_C(0xad) ? UINT32_C(0x141a0) : UINT32_C(0x14110);
        e->a0.known = 1u; e->a0.value = 0u;
        s->phase = WAIT_9EF0;
    } else if (s->phase == READY_E20C) {
        e->target = UINT32_C(0xe20c); e->resume = UINT32_C(0x14114);
        s->phase = WAIT_E20C;
    } else if (s->phase == READY_FINAL) {
        e->target = s->command == UINT32_C(0xad) ? UINT32_C(0x1400c) : UINT32_C(0x13f66);
        e->resume = s->command == UINT32_C(0xad) ? UINT32_C(0x141aa) : UINT32_C(0x14120);
        e->a0.known = 1u; e->a0.value = s->entry_a0;
        e->a1.known = 1u; e->a1.value = s->command;
        if (s->command == UINT32_C(0xae)) { e->a2.known = 1u; e->a2.value = 1u; }
        s->phase = WAIT_FINAL;
    } else { return REJECT; }
    return CALL;
}
uint32_t resume(state *s, uint32_t target, uint32_t returned_a0, uint32_t *exit_pc)
{
    *exit_pc = 0u;
    if (s->phase == WAIT_92F2 && target == UINT32_C(0x92f2)) {
        if (returned_a0 != 0u) { s->phase = DONE; *exit_pc = UINT32_C(0x14098); return EXIT; }
        s->phase = READY_90B0;
    } else if (s->phase == WAIT_90B0 && target == UINT32_C(0x90b0)) {
        s->phase = READY_81AA;
    } else if (s->phase == WAIT_81AA && target == UINT32_C(0x81aa)) {
        s->phase = returned_a0 != 0u ? READY_9EF0 : READY_FINAL;
    } else if (s->phase == WAIT_9EF0 && target == UINT32_C(0x9ef0)) {
        s->phase = s->command == UINT32_C(0xae) ? READY_E20C : READY_FINAL;
    } else if (s->phase == WAIT_E20C && target == UINT32_C(0xe20c)) {
        s->phase = READY_FINAL;
    } else if (s->phase == WAIT_FINAL && target == (s->command == UINT32_C(0xad) ? UINT32_C(0x1400c) : UINT32_C(0x13f66))) {
        s->phase = DONE; *exit_pc = UINT32_C(0x14098); return EXIT;
    } else { return REJECT; }
    return CALL;
}
"""

# Maximal munch for the closed vocabulary. Unknown characters fail closed.
TOKEN = re.compile(r"[A-Za-z_][A-Za-z_0-9]*|(?:0[xX][0-9A-Fa-f]+|[0-9]+)[uU]?|->|==|!=|&&|[{}();,*&#<>=?.:]|/\*[^*]*\*+(?:[^/*][^*]*\*+)*/|//[^\r\n]*|[ \t\r\n\v\f]+")


def tokens(source):
    if re.search(r"(?:\\|\?\?/)(?:\r\n|\n|\r)", source):
        raise ValueError("phase-2 line splice")
    # Preprocessor directives are line-sensitive; do not erase their newline.
    if not re.match(r"\A\s*#include[ \t]+<stdint\.h>[ \t]*(?:\r\n|\n|\r)", source) or source.count("#") != 1:
        raise ValueError("unsupported directive")
    result = []
    pos = 0
    while pos < len(source):
        match = TOKEN.match(source, pos)
        if not match:
            raise ValueError("unsupported token at offset %d" % pos)
        text = match.group()
        if not (text.isspace() or text.startswith("/*") or text.startswith("//")):
            result.append(text)
        pos = match.end()
    return result


def structure_guard(source):
    if tokens(source) != tokens(EXPECTED):
        raise ValueError("candidate token structure differs")


def check_candidate(data):
    structure_guard(data.decode("ascii"))
    if hashlib.sha256(data).hexdigest() != SELF_SHA256:
        raise ValueError("local candidate snapshot hash differs")


class StaticTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = CANDIDATE.read_bytes()
        cls.source = cls.data.decode("ascii")

    def test_current_candidate(self):
        check_candidate(self.data)

    def test_five_real_mutations_rejected_by_structure_before_hash(self):
        mutations = (
            ("returned_a0 != 0u) {", "returned_a0 == 0u) {"),
            ("target == UINT32_C(0x92f2)", "target == UINT32_C(0x92f3)"),
            ("e->target = UINT32_C(0x90b0)", "e->target = UINT32_C(0x90b2)"),
            ("e->a0.value = s->a2", "e->a0.value = s->a3"),
            ("UINT32_C(0x14184) : UINT32_C(0x140f6)", "UINT32_C(0x14186) : UINT32_C(0x140f6)"),
        )
        for old, new in mutations:
            with self.subTest(old=old):
                self.assertEqual(self.source.count(old), 1)
                changed = self.source.replace(old, new, 1).encode("ascii")
                self.assertNotEqual(changed, self.data)
                with mock.patch.object(hashlib, "sha256", side_effect=AssertionError("hash called first")):
                    with self.assertRaisesRegex(ValueError, "token structure"):
                        check_candidate(changed)

    def test_splices_rejected_before_comment_processing(self):
        for newline in ("\n", "\r\n", "\r"):
            for slash in ("\\", "??/"):
                with self.subTest(newline=repr(newline), slash=slash):
                    with self.assertRaisesRegex(ValueError, "phase-2"):
                        structure_guard(self.source.replace("/* Fresh", "/* Fresh" + slash + newline, 1))

    def test_closed_tokens_and_comment_whitespace(self):
        structure_guard(self.source.replace("typedef struct", "typedef /* note */ struct", 1))
        with self.assertRaises(ValueError):
            structure_guard(self.source + " @")


if __name__ == "__main__":
    unittest.main()
