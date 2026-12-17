#!/usr/bin/env python3
"""
run_voss.py -- run VoSS from the command line, without the interactive menu.

Writes, for every run, a folder with:
  params.json   every parameter used (so the run can be repeated exactly)
  centers.csv   mean F1/F2/length of each vowel class at every logged step
                (one row per class per step; 'generation' = step / lifespan)
  words.csv     final per-word prototypes and their displacement
  summary.txt   short text summary (also printed)

Examples
  python3 run_voss.py --preset spanish                      # paper's Spanish settings
  python3 run_voss.py --preset danish --armchair on         # paper's Danish Fig 7 settings
  python3 run_voss.py --preset spanish --armchair both --seeds 1 2 3
  python3 run_voss.py --preset spanish --generations 20      # 20 full lifespans
  python3 run_voss.py --preset default --generations 5 --set perception=1.0 contact_agents=30
  python3 run_voss.py --list-presets

The menu program (python3 Game_fns.py) still works as before.

No window is opened unless you pass --plots, so this runs on servers and
clusters with no display. (--plots needs Tk and a display; on a Linux
server use: xvfb-run -a python3 run_voss.py ... --plots)

A run is reproducible: the same preset, parameters and --seed give the
same output. Logging does not change the simulation (the random state is
saved and restored around each log step).
"""
import argparse, builtins, contextlib, csv, io, json, os, random, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

# ---------------------------------------------------------------- presets
# Values for the paper presets were decoded from the published figure files
# (Fulop & Scott 2019) and the repo GIFs; see docs/WHAT_CHANGED_SINCE_2019.md.
PAPER_COMMON = dict(perception=1.0, prox=-1, phone_radius=0, phone_radius_noise=0.25,
                    num_repeats=20, contact_words=25, adapt_perc=0)
PRESETS = {
    "default": dict(
        _about="The code's own current defaults (perception 3.0, Arrernte), 1 cycle.",
        _cycles=1),
    "spanish": dict(PAPER_COMMON, lang_fn="spanish", fam_size=2, contact_agents=20,
        armchair_var=False, _sampling="vowels", _cycles=20,
        _about="Paper Fig 6: Spanish, vowel sampling, family 2, 20 contacts, 20 cycles (about 1.5 lifespans)."),
    "danish": dict(PAPER_COMMON, lang_fn="danish", fam_size=4, contact_agents=0,
        armchair_var=True, _sampling="phones", _cycles=10,
        _about="Paper Fig 7: Danish, phone sampling, family 4, no outside contacts, armchair, 10 cycles (about 1.25 lifespans)."),
    "danish_gif": dict(PAPER_COMMON, lang_fn="danish", fam_size=2, contact_agents=50,
        armchair_var=True, _sampling="phones", _cycles=40,
        _about="Repo GIF danish_phones_shift.gif: Danish, family 2, 50 contacts, armchair, 40 cycles (about 2 lifespans)."),
    # Section 6 Karaja runs (perception 2.0, noise .25, add-on 1.0, 200 cycles). The PDF does not
    # give family/contacts/sampling for these; family 2, 20 contacts, phone sampling are assumed.
    "karaja_fig8": dict(PAPER_COMMON, lang_fn="karaja", perception=2.0, prox=1.0, fam_size=2,
        contact_agents=20, child_conflicts=True, merge_chance=49, _sampling="phones", _cycles=200,
        _about="PDF Fig 8: Karaja, conflict resolution on, merging and shifting, 200 cycles (about 6 lifespans)."),
    "karaja_fig9": dict(PAPER_COMMON, lang_fn="karaja", perception=2.0, prox=1.0, fam_size=2,
        contact_agents=20, child_conflicts=True, merge_chance=0, _sampling="phones", _cycles=200,
        _about="PDF Fig 9: as Fig 8 but merging only."),
    "karaja_fig10": dict(PAPER_COMMON, lang_fn="karaja", perception=2.0, prox=1.0, fam_size=2,
        contact_agents=20, child_conflicts=True, merge_chance=100, _sampling="phones", _cycles=200,
        _about="PDF Fig 10: as Fig 8 but shifting only."),
    "karaja_fig12": dict(PAPER_COMMON, lang_fn="karaja", perception=2.0, prox=-1, fam_size=2,
        contact_agents=20, child_conflicts=False, _sampling="phones", _cycles=200,
        _about="PDF Fig 12: as Fig 8 but proximity effects disabled."),
    "welsh": dict(perception=0.75, prox=-1, phone_radius=0.5, phone_radius_noise=0.5,
        num_repeats=20, lang_fn="welsh", fam_size=2, contact_agents=50, contact_words=10,
        _sampling="phones", _cycles=100,
        _about="Paper's Welsh settings (perception .75, phone .5, noise .5), 100 cycles (about 3.5 lifespans)."),
}


def parse_value(s):
    try:
        return json.loads(s)
    except ValueError:
        return {"true": True, "false": False}.get(s.lower(), s)


def load_game():
    """Import the simulation modules with the interactive menu disabled."""
    real_input = builtins.input
    builtins.input = lambda *a: "stop"
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            import Game_fns, Convention, Agent
    finally:
        builtins.input = real_input
    return Game_fns, Convention, Agent


def class_centers(g):
    """Mean position of each base vowel class over the adults' word prototypes."""
    c = g.convention
    g.find_prototypes(g.age_adult, g.age_limit)
    bvd = c.base_vowel_dict
    by = {}
    for p in c.proto_dict.values():
        cls = p.name.split("][")[1]
        by.setdefault(cls, []).append(p)
    rows = []
    for cls, ps in sorted(by.items()):
        e1 = sum(p.e1 for p in ps) / len(ps)
        e2 = sum(p.e2 for p in ps) / len(ps)
        ln = sum(p.length for p in ps) / len(ps)
        f1, f2 = ps[0].to_hz_praat(e1, e2)
        o = bvd.get(cls)
        disp = sum(p.euc(o) for p in ps) / len(ps) if o is not None else ""
        rows.append(dict(cls=cls, n_words=len(ps), e1=round(e1, 4), e2=round(e2, 4),
                         f1_hz=round(f1, 1), f2_hz=round(f2, 1), length_ms=round(ln, 1),
                         mean_disp_erb=(round(disp, 4) if disp != "" else "")))
    return rows


def word_rows(g):
    c = g.convention
    g.find_prototypes(g.age_adult, g.age_limit)
    bvd = c.base_vowel_dict
    out = []
    for p in sorted(c.proto_dict.values(), key=lambda p: p.name):
        cls = p.name.split("][")[1]
        o = bvd.get(cls)
        # majority category among adults (nearest IPA prototype to each adult's percept)
        cnt, n = {}, 0
        for grp in g.population:
            if grp[0].age < g.age_adult:
                continue
            for a in grp:
                w = a.idio.get(p.name)
                if w is not None and w.percept is not None:
                    k = c.match_proto(w.percept, True).name
                    cnt[k] = cnt.get(k, 0) + 1
                    n += 1
        top = max(cnt, key=cnt.get) if cnt else ""
        f1, f2 = p.to_hz_praat(p.e1, p.e2)
        out.append(dict(word=p.name.strip("'"), cls=cls, f1_hz=round(f1, 1), f2_hz=round(f2, 1),
                        length_ms=round(p.length, 1),
                        disp_erb=(round(p.euc(o), 4) if o is not None else ""),
                        majority_category=top, majority_share=(round(cnt[top] / n, 3) if n else ""),
                        changed=(top != cls) if top else ""))
    return out


CONFLICTS = {}


def count_conflicts(Agent):
    '''Count proximity-conflict resolutions (no effect on the simulation).'''
    A = Agent.Agent
    for name, label in (("merge_mid", "midpoint_merges"), ("merge_abs", "absorptions"),
                        ("shift_wall_bias", "shifts"), ("shift_away", "shifts")):
        f = getattr(A, name)
        if getattr(f, "_counted", False):
            continue
        def wrap(self, *a, _f=f, _l=label):
            CONFLICTS[_l] = CONFLICTS.get(_l, 0) + 1
            return _f(self, *a)
        wrap._counted = True
        setattr(A, name, wrap)


def run_one(args, preset_name, armchair, seed, outdir):
    Game_fns, Convention, Agent = load_game()
    Agent.CROSS_CAT_DIAG = args.diagnostics
    count_conflicts(Agent)
    CONFLICTS.clear()
    pre = dict(PRESETS[preset_name])
    sampling = pre.pop("_sampling", None)
    cycles = pre.pop("_cycles", 1)
    pre.pop("_about", None)
    params = dict(pre)
    params.update(args.set)
    if armchair is not None:
        params["armchair_var"] = armchair
    if args.cycles:
        cycles = args.cycles
    if args.generations:
        cycles = 10 ** 9            # stop by step count instead (see step() below)
    if args.sampling:
        sampling = args.sampling

    random.seed(seed)
    log = io.StringIO()
    with contextlib.redirect_stdout(log):
        g = Game_fns.Game_fns()
        g.show = False
        for k, v in params.items():
            if not hasattr(g, k):
                sys.exit("unknown parameter: %s (see Game_fns.__init__ for names)" % k)
            setattr(g, k, v)
        g.base = g.languages[g.lang_fn]
        g.age_adult = int(g.age_limit / 10) + 1
        g.max_groups = g.age_limit
        g.num_cycles = cycles
        if sampling == "vowels":
            g.sample_report, g.find_prototypes = g.vowel_sampling, g.vowel_protos
        elif sampling == "phones":
            g.sample_report, g.find_prototypes = g.percept_sampling, g.percept_protos
        g.convention = Convention.Convention(False, g.color_on, g.lex_size)
        g.convention.str_to_protos(g.base)
        g.convention.plot = g.convention.plot_spots
        g.use_ipa_symbols = False
        save_chart = g.displacement_report                  # used below for --plots
        g.displacement_report = lambda *a, **k: None       # the menu's end-of-run window waits for a click

    used = {k: getattr(g, k) for k in (
        "lang_fn", "perception", "prox", "phone_radius", "phone_radius_noise", "adapt_perc",
        "armchair_var", "length_flag", "l_prod", "l_perc", "fam_size", "contact_agents",
        "contact_words", "num_repeats", "lex_size", "anc_group_size", "growth_rate",
        "population_max", "age_limit", "age_adult", "social",
        "child_conflicts", "reweigh", "merge_chance")}
    used.update(cycles=(None if args.generations else cycles), generations=args.generations, sampling=("vowels" if g.find_prototypes == g.vowel_protos else "phones"),
                seed=seed, preset=preset_name, log_every=args.log_every)
    os.makedirs(outdir, exist_ok=True)
    json.dump(used, open(os.path.join(outdir, "params.json"), "w"), indent=1)

    # log vowel centres without disturbing the simulation's random stream
    step_no = [0]
    fcsv = open(os.path.join(outdir, "centers.csv"), "w", newline="")
    cw = csv.DictWriter(fcsv, fieldnames=["step", "generation", "cycle", "agents", "cls", "n_words",
                                          "e1", "e2", "f1_hz", "f2_hz", "length_ms", "mean_disp_erb"])
    cw.writeheader()

    def snapshot():
        st = random.getstate()
        with contextlib.redirect_stdout(io.StringIO()):
            rows = class_centers(g)
        random.setstate(st)
        for r in rows:
            r.update(step=step_no[0], generation=round(step_no[0] / g.age_limit, 3),
                     cycle=g.curr_cycle, agents=g.total_agents)
            cw.writerow(r)
        fcsv.flush()

    orig_step = g.step
    t0 = time.time()

    def step():
        orig_step()
        step_no[0] += 1
        if step_no[0] % args.log_every == 0:
            snapshot()
        if args.generations and step_no[0] >= args.generations * g.age_limit:
            g.curr_cycle = g.cycle_lim          # end the run after N full lifespans
        if args.progress and step_no[0] % g.age_limit == 0:
            sys.stderr.write("  %s: generation %d done (%d agents, %.0f s)\n" % (
                os.path.basename(outdir), step_no[0] // g.age_limit, g.total_agents, time.time() - t0))
    g.step = step

    orig_strap = g.strap_game

    def strap(reset):
        orig_strap(reset)
        snapshot()                  # step 0 = the ancestors
    g.strap_game = strap

    cwd = os.getcwd()
    os.chdir(outdir)                # game_driver writes its own text report here
    try:
        with contextlib.redirect_stdout(log):
            random.seed(seed)
            g.game_driver()
            if args.plots:
                save_chart("final")             # saves <name>_shift.eps in the run folder
    finally:
        os.chdir(cwd)
    fcsv.close()

    with contextlib.redirect_stdout(io.StringIO()):
        words = word_rows(g)
    with open(os.path.join(outdir, "words.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(words[0].keys()))
        w.writeheader()
        w.writerows(words)
    if args.keep_log:
        open(os.path.join(outdir, "program_output.txt"), "w").write(log.getvalue())

    changed = [x for x in words if x["changed"] is True]
    quality = [x for x in changed if x["majority_category"].rstrip(":") != x["cls"].rstrip(":")]
    disp = [x["disp_erb"] for x in words if x["disp_erb"] != ""]
    s = []
    s.append("run %s  (preset %s, armchair %s, seed %d)" % (os.path.basename(outdir), preset_name,
                                                               "on" if g.armchair_var else "off", seed))
    s.append("  %d steps = %.2f lifespans, %d agents at end, %d interactions, %.0f s" % (
        step_no[0], step_no[0] / g.age_limit, g.total_agents, g.total_interactions, time.time() - t0))
    s.append("  mean displacement %.3f ERB (max %.3f) over %d words" % (
        sum(disp) / len(disp), max(disp), len(disp)))
    s.append("  words whose majority vowel changed: %d (quality %d, length only %d)" % (
        len(changed), len(quality), len(changed) - len(quality)))
    s.append("  proximity conflicts resolved: %d midpoint merges, %d absorptions, %d shifts" % (
        CONFLICTS.get("midpoint_merges", 0), CONFLICTS.get("absorptions", 0), CONFLICTS.get("shifts", 0)))
    if "language has died" in log.getvalue():
        s.append("  WARNING: the language died (no speakers to learn from)")
    txt = "\n".join(s)
    open(os.path.join(outdir, "summary.txt"), "w").write(txt + "\n")
    print(txt)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--preset", default="spanish", choices=sorted(PRESETS))
    ap.add_argument("--armchair", choices=["on", "off", "both", "preset"], default="preset",
                    help="armchair mode on, off, both (one run each), or as the preset says")
    ap.add_argument("--generations", type=int,
                    help="run exactly N lifespans (N x age_limit steps); overrides the preset's cycles")
    ap.add_argument("--cycles", type=int,
                    help="the program's own 'cycles' count (overrides the preset). NOTE: after the first "
                         "lifespan the program counts one cycle per step, so 20 cycles = about 1.5 lifespans")
    ap.add_argument("--seeds", type=int, nargs="+", default=[1])
    ap.add_argument("--sampling", choices=["vowels", "phones"])
    ap.add_argument("--set", nargs="*", default=[], metavar="NAME=VALUE",
                    help="any Game_fns parameter, e.g. perception=1.0 contact_agents=30 age_limit=60")
    ap.add_argument("--log-every", type=int, default=1, help="log vowel centres every N steps")
    ap.add_argument("--out", default="runs", help="folder for results (default ./runs)")
    ap.add_argument("--plots", action="store_true", help="save the end-of-run displacement chart (needs a display)")
    ap.add_argument("--diagnostics", action="store_true", help="print the CROSS-CAT matching diagnostic")
    ap.add_argument("--keep-log", action="store_true", help="save the program's own console output")
    ap.add_argument("--quiet", dest="progress", action="store_false")
    ap.add_argument("--list-presets", action="store_true")
    args = ap.parse_args()
    if args.list_presets:
        for k in sorted(PRESETS):
            print("%-11s %s" % (k, PRESETS[k]["_about"]))
        return
    sets = {}
    for kv in args.set:
        if "=" not in kv:
            sys.exit("--set wants NAME=VALUE, got " + kv)
        k, v = kv.split("=", 1)
        sets[k] = parse_value(v)
    args.set = sets
    arms = {"on": [True], "off": [False], "both": [False, True], "preset": [None]}[args.armchair]
    for seed in args.seeds:
        for arm in arms:
            tag = "" if arm is None else ("_armchair" if arm else "_normal")
            name = "%s%s_s%d" % (args.preset, tag, seed)
            run_one(args, args.preset, arm, seed, os.path.join(args.out, name))


if __name__ == "__main__":
    main()
