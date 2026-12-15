"""Write a CM1 namelist.input from the r21.1 template with overrides.

usage: cm1_namelist.py TEMPLATE OUT key=value [key=value ...]
Values are written verbatim (quote strings yourself, e.g. terrain_flag=.true.).
"""
import re
import sys

tpl, out, *pairs = sys.argv[1:]
s = open(tpl).read()
for kv in pairs:
    k, v = kv.split("=", 1)
    s, n = re.subn(rf"(?m)^(\s*{re.escape(k)}\s*=\s*)[^,\n]*,", lambda m: f"{m.group(1)}{v},", s)
    if n != 1:
        sys.exit(f"{k}: matched {n} times")
open(out, "w").write(s)
