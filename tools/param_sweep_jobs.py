# prints "name<TAB>seed<TAB>json" lines for the parameter checks
import json
B = {"lang_fn": "spanish", "num_repeats": 20, "anc_group_size": 100}  # sweep baseline: current defaults, Spanish, paper num_repeats=20, smaller ancestor group for speed
def J(name, seed, **kw):
    p = dict(B); p.update(kw); print(f"{name}\t{seed}\t{json.dumps(p)}")
for s in (1, 2):
    J("base", s)
    # no-vowel-change modes
    J("null_all", s, phone_radius_noise=0, phone_radius=0, prox=-1, adapt_perc=0)
    J("null_all_l0", s, phone_radius_noise=0, phone_radius=0, prox=-1, adapt_perc=0, l_prod=0)
    J("para_sapir", s, paradigm="sapir")
    J("para_chomsky", s, paradigm="chomsky")
    # production noise
    for n in (0, 0.5, 1.0): J(f"noise_{n}", s, phone_radius_noise=n)
    # perception
    for p in (0.5, 1.0): J(f"perc_{p}", s, perception=p)
    # imitation radius at high and low perception
    J("phone_1.0", s, phone_radius=1.0)
    J("perc0.5_phone_1.0", s, perception=0.5, phone_radius=1.0)
    # length
    J("lenflag_off", s, length_flag=False)
    for v in (10, 100): J(f"lprod_{v}", s, l_prod=v)
    for v in (10, 100): J(f"lperc_{v}", s, l_perc=v)
    # crowding / armchair
    J("prox_1.0", s, prox=1.0)
    J("armchair", s, armchair_var=True)
    J("armchair_prox_1.0", s, armchair_var=True, prox=1.0)
    # other
    J("adapt_0.1", s, adapt_perc=0.1)
    J("social_4", s, social=4)
    J("sampling_vowels", s, sampling="vowels")
