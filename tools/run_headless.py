"""Headless, seeded runner for VoSS.

Usage: xvfb-run -a python run_voss.py CODE_DIR OUT_JSON SEED 'JSON_PARAMS' [IMG_PREFIX]

JSON_PARAMS keys are Game_fns attribute names (perception, prox, phone_radius,
phone_radius_noise, adapt_perc, length_flag, l_prod, l_perc, fam_size,
contact_agents, contact_words, num_repeats, armchair_var, social, lang_fn,
lex_size, num_cycles, anc_group_size, age_limit, growth_rate, ...), plus the
special keys "paradigm" (calls a *_presets method first) and "sampling"
("vowels" or "phones").
"""
import sys, os, json, io, random, contextlib, time, re

code_dir, out_json, seed, params = sys.argv[1], os.path.abspath(sys.argv[2]), int(sys.argv[3]), json.loads(sys.argv[4])
img_prefix = os.path.abspath(sys.argv[5]) if len(sys.argv) > 5 else None
sys.path.insert(0, os.path.abspath(code_dir))
workdir = os.path.dirname(os.path.abspath(out_json))
os.chdir(workdir)  # shifting_report writes a .txt into cwd

import graphics
graphics.GraphWin.getMouse = lambda self: graphics.Point(0, 0)  # never block on clicks
import builtins
_inp = builtins.input
builtins.input = lambda *a: "stop"   # the module calls menu() at import time; exit it at once
with contextlib.redirect_stdout(io.StringIO()):
    import Game_fns, Convention, Agent
    Agent.CROSS_CAT_DIAG = False   # diagnostic print only; no effect on the simulation
builtins.input = _inp

random.seed(seed)
log = io.StringIO()
t0 = time.time()
with contextlib.redirect_stdout(log):
    g = Game_fns.Game_fns()
    g.show = False
    g.pause_time = 1
    para = params.pop("paradigm", None)
    if para:
        g.set_paradigm(get=para)
    samp = params.pop("sampling", None)
    for k, v in params.items():
        if not hasattr(g, k):
            raise SystemExit("unknown parameter " + k)
        setattr(g, k, v)
    if "lang_fn" in params:
        g.base = g.languages[g.lang_fn]
    if samp == "vowels":
        g.sample_report, g.find_prototypes = g.vowel_sampling, g.vowel_protos
    elif samp == "phones":
        g.sample_report, g.find_prototypes = g.percept_sampling, g.percept_protos
    # rebuild convention so lex_size / language / show take effect
    g.convention = Convention.Convention(g.show, g.color_on, g.lex_size)
    g.convention.str_to_protos(g.base)
    g.convention.plot = g.convention.plot_spots
    g.use_ipa_symbols = False
    g.age_adult = int(g.age_limit / 10) + 1
    random.seed(seed)
    g.game_driver()
runtime = time.time() - t0

# ---- metrics ----
c = g.convention
min_age = g.age_adult if g.avg_adults_only else 0
g.find_prototypes(min_age, g.age_limit)
base = g.base.split(", ")
bvd = c.base_vowel_dict
words = []
for p in c.proto_dict.values():
    cls = p.name.split("][")[1]
    o = bvd.get(cls)
    words.append(dict(word=p.name, cls=cls, carriers=p.carriers,
                      e1=p.e1, e2=p.e2, length=p.length,
                      disp=(p.euc(o) if o is not None else None),
                      dlen=(p.length - o.length if o is not None else None)))
by_cls = {}
for w in words:
    if w["disp"] is not None:
        by_cls.setdefault(w["cls"], []).append(w)
cls_summary = {k: dict(n=len(v), mean_disp=sum(x["disp"] for x in v) / len(v),
                       mean_dlen=sum(x["dlen"] for x in v) / len(v)) for k, v in by_cls.items()}
disps = [w["disp"] for w in words if w["disp"] is not None]

# sound changes: words whose majority category (nearest IPA proto) differs from the ancestor's
changes = []
for w in sorted(c.lexicon.values(), key=lambda W: W.id):
    anc = w.id.split("][")[1]
    cnt = {}
    n = 0
    for grp in g.population:
        if grp[0].age < g.age_adult:
            continue
        for a in grp:
            if w.id in a.idio and a.idio[w.id].percept is not None:
                pr = c.match_proto(a.idio[w.id].percept, True).name
                cnt[pr] = cnt.get(pr, 0) + 1
                n += 1
    if cnt:
        top = max(cnt, key=cnt.get)
        if top != anc:
            changes.append(dict(word=w.id, from_=anc, to=top, share=cnt[top] / n))

# repertoire stats for adults
rep_sizes, multi = [], 0
for grp in g.population:
    if grp[0].age < g.age_adult:
        continue
    for a in grp:
        rep_sizes.append(len(a.repertoire))
        names = [v.name for v in a.repertoire]
        if len(names) != len(set(names)):
            multi += 1

if img_prefix:
    with contextlib.redirect_stdout(io.StringIO()):
        try:
            protos = [p for p in c.proto_dict.values()]
            c.close_win()
            c.show_displacement("seed %d %s" % (seed, json.dumps(params)[:80]), protos, 1)
            c.save_win(img_prefix)
            c.close_win()
        except Exception as e:
            print("image failed", e)

res = dict(seed=seed, params=params, paradigm=para, runtime_s=runtime,
           total_agents=g.total_agents, interactions=g.total_interactions,
           n_words=len(words), mean_disp=(sum(disps) / len(disps) if disps else None),
           max_disp=(max(disps) if disps else None), cls=cls_summary,
           n_changes=len(changes), changes=changes,
           mean_rep=(sum(rep_sizes) / len(rep_sizes) if rep_sizes else None),
           adults_with_duplicate_class=multi, n_adults=len(rep_sizes),
           language_died=("language has died" in log.getvalue()),
           log_tail=log.getvalue()[-1500:])
json.dump(res, open(out_json, "w"), indent=1, default=str)
print(json.dumps({k: res[k] for k in ("seed", "runtime_s", "mean_disp", "max_disp", "n_changes", "mean_rep", "interactions")}, default=str))
