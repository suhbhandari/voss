import json, glob, os, sys
from collections import Counter
D = sys.argv[1] if len(sys.argv) > 1 else "runs/sweep"
R = {}
for f in glob.glob(D + "/*.json"):
    n = os.path.basename(f)[:-5]; name, s = n.rsplit("_s", 1)
    R.setdefault(name, {})[int(s)] = json.load(open(f))
def row(name, r):
    lens = [w for w in r["cls"].values()]
    dl = sum(abs(v["mean_dlen"]) * v["n"] for v in lens) / max(1, sum(v["n"] for v in lens))
    kinds = Counter((c["from_"], c["to"]) for c in r["changes"])
    qual = sum(v for (a, b), v in kinds.items() if a.rstrip(":") != b.rstrip(":"))
    return dict(disp=r["mean_disp"], maxd=r["max_disp"], chg=r["n_changes"], qual=qual, lenchg=r["n_changes"] - qual,
                rep=r["mean_rep"], dlen=dl, inter=r["interactions"], words=r["n_words"], rt=r["runtime_s"], died=r["language_died"])
order = ["base","null_all","null_all_l0","para_sapir","para_chomsky","noise_0","noise_0.5","noise_1.0","perc_0.5","perc_1.0",
         "phone_1.0","perc0.5_phone_1.0","lenflag_off","lprod_10","lprod_100","lperc_10","lperc_100","prox_1.0","armchair",
         "armchair_prox_1.0","adapt_0.1","social_4","sampling_vowels"]
base = R.get("base", {})
print("%-20s %4s %6s %6s %5s %5s %5s %6s %6s %9s %5s %s" % ("setting","seed","disp","maxd","chg","qual","len","rep","|dlen|","interact","rt","same-seed identical to base?"))
for name in order + sorted(set(R) - set(order)):
    for s, r in sorted(R.get(name, {}).items()):
        x = row(name, r)
        ident = ""
        if name != "base" and s in base:
            b = base[s]
            ident = "IDENTICAL" if all(r[k] == b[k] for k in ("interactions","n_changes","changes","mean_rep","cls","mean_disp")) else ""
        print("%-20s %4d %6.3f %6.3f %5d %5d %5d %6.2f %6.1f %9d %5.0f %s%s" % (name, s, x["disp"] or 0, x["maxd"] or 0, x["chg"], x["qual"], x["lenchg"], x["rep"] or 0, x["dlen"], x["inter"], x["rt"], ident, " DIED" if x["died"] else ""))
