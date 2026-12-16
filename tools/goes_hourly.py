import sys; sys.path.insert(0, '/w/tools')
import fetch_goes as g
out, y, doy = sys.argv[1:4]; step = int(sys.argv[4]); hrs = sys.argv[5:]
for hh in hrs:
    ks = sorted(g.keys(y, doy, hh))[::step]
    for k in ks:
        print(g.one(out, k), flush=True)
