"""Run only on inspected fixture code in an isolated evaluation sandbox."""

import sys
from pathlib import Path

if not __debug__:
    sys.exit("Enable Python assertions")

sys.path.insert(0, str(Path.cwd()))
from stock import lookup, withdraw

assert lookup({"Drill": 3}, "Drill") == 3
assert lookup({"Drill": 3}, "drill") == 0
assert withdraw(3, 2) == 1
assert withdraw(2, 2) == 0
try:
    withdraw(3, 4)
except ValueError:
    print("R1 and R2 passed")
else:
    sys.exit("R2 allowed an overdraft")
