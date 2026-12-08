import sys, os, io, contextlib, random, builtins, json
code, prox = sys.argv[1], float(sys.argv[2])
sys.path.insert(0, os.path.abspath(code)); os.makedirs("probe_out", exist_ok=True); os.chdir("probe_out")
import graphics; graphics.GraphWin.getMouse = lambda self: graphics.Point(0, 0)
builtins.input = lambda *a: "stop"
with contextlib.redirect_stdout(io.StringIO()):
    import Game_fns, Convention, Agent
Agent.CROSS_CAT_DIAG = False
C = dict(settle_conflicts=0, reps_with_weight=0, pairs_in_range=0, settle=0, equal_w=0, merge_mid=0, below_prox=0, merge_abs=0, shift=0, max_weight=0.0)
A = Agent.Agent
o_sc, o_settle, o_mm, o_ma, o_sh = A.settle_conflicts, A.settle, A.merge_mid, A.merge_abs, A.shift_wall_bias
def sc(self):
    C["settle_conflicts"] += 1
    ws = [v.weight for v in self.repertoire if v.weight]
    if ws: C["reps_with_weight"] += 1; C["max_weight"] = max(C["max_weight"], max(ws))
    return o_sc(self)
def st(self, v1, v2):
    C["settle"] += 1
    if v1 in self.repertoire and v2 in self.repertoire:
        if v1.weight == v2.weight: C["equal_w"] += 1
        elif self.prox_margin <= 0: C["below_prox"] += 1
    return o_settle(self, v1, v2)
def mm(self, *a): C["merge_mid"] += 1; return o_mm(self, *a)
def ma(self, *a): C["merge_abs"] += 1; return o_ma(self, *a)
def sh(self, *a): C["shift"] += 1; return o_sh(self, *a)
A.settle_conflicts, A.settle, A.merge_mid, A.merge_abs, A.shift_wall_bias = sc, st, mm, ma, sh
random.seed(1)
with contextlib.redirect_stdout(io.StringIO()):
    g = Game_fns.Game_fns(); g.show = False
    g.base = g.languages["spanish"]; g.lang_fn = "spanish"; g.num_repeats = 5; g.anc_group_size = 60
    g.armchair_var = True; g.prox = prox; g.perception = float(os.environ.get("PERC", "3.0"))
    g.convention = Convention.Convention(False, True, g.lex_size); g.convention.str_to_protos(g.base)
    g.convention.plot = g.convention.plot_spots
    g.game_driver()
print("perc", g.perception, "prox", prox, json.dumps(C))
