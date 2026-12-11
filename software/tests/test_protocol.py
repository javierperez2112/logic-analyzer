"""protocol.py must match firmware/src/proto.h."""
import os
import re
import shutil
import subprocess
import tempfile
import unittest

from instrumento import protocol as P

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PROTO_H = os.path.join(ROOT, "firmware", "src", "proto.h")


class TestProtocol(unittest.TestCase):
    def test_constants_match(self):
        with open(PROTO_H, encoding="utf-8") as f:
            src = f.read()
        defs = dict(re.findall(r"^#define\s+([A-Z_0-9]+)\s+(0x[0-9A-Fa-f]+|\d+)", src, re.M))
        self.assertGreater(len(defs), 40)
        for name, val in defs.items():
            with self.subTest(name=name):
                self.assertTrue(hasattr(P, name), f"{name} missing in protocol.py")
                self.assertEqual(getattr(P, name), int(val, 0))

    def test_struct_sizes_match_c(self):
        cc = shutil.which("gcc")
        if not cc:
            self.skipTest("no host C compiler")
        names = list(P.SIZES)
        prog = "#include <stdio.h>\n#include \"proto.h\"\nint main(void){\n" + "".join(
            f'printf("%u\\n", (unsigned)sizeof({n}));\n' for n in names) + "return 0;}\n"
        with tempfile.TemporaryDirectory() as d:
            c, exe = os.path.join(d, "s.c"), os.path.join(d, "s.exe")
            with open(c, "w") as f:
                f.write(prog)
            # proto.h includes pico/types.h only through other headers; give it a stub dir
            os.makedirs(os.path.join(d, "pico"))
            with open(os.path.join(d, "pico", "types.h"), "w"):
                pass
            subprocess.run([cc, "-I", os.path.dirname(PROTO_H), "-I", d, c, "-o", exe], check=True)
            sizes = [int(x) for x in subprocess.run([exe], capture_output=True, text=True, check=True).stdout.split()]
        for n, s in zip(names, sizes):
            with self.subTest(struct=n):
                self.assertEqual(P.SIZES[n], s)


if __name__ == "__main__":
    unittest.main()
