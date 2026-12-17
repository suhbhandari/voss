# What changed since the 2019 public release

The 2019 code is kept unchanged on the branch `archive-2019-public` (upstream commit `e83754b`).
`master` is that code plus the lab's later development work and the 2026 maintenance changes below.

## 1. Development work after 2019 (from the lab's working copy)

| Change | Where | Effect on results |
|---|---|---|
| **Vowel-length parameters** `l_prod` (length production noise, ±ms) and `l_perc` (length matching window, ms). Menu commands `lenprod` / `lenperc`. | Agent, Game_fns | `l_perc` replaces the old rule of matching within 50% of a phone's length. |
| **Homophone-check fix** in `Agent.no_homo`. The candidate word is now built with the *candidate* vowel (`phone_n`). The old code rebuilt the word with its own vowel, so it always refused a switch to another category. | Agent.py, `no_homo` | **Large.** Children can now re-file a known word under a different vowel category, as long as no homophone results. Together with a wide perception margin, this produces vowel mergers. See the parameter-check write-up, finding 1. |
| **Default perception 3.0** (was 1.0), default language Arrernte (was Welsh), `show` on. | Game_fns `__init__` | Perception 3.0 is a very wide recognition margin. At 3.0, Spanish loses categories even with every noise source off. At 1.0 it does not. |
| Word order shuffled when sampling a speaker's words ("suggested by Sean"). | Game_fns `sample_agent_words` | Small. |
| CROSS-CAT diagnostic that traces cross-category matches. | Agent `vowel_match_nh` | None. Print only, now off by default. |
| `ipa.py` symbol table; Phoneme.py rewritten as a phonology test driver. | | None. |

## 2. Word.py: reconstructed

The development code calls `Word.Word(onset, nucleus, coda, l_prod, percept, pn)`. The only
Word.py available is the 2017 public one, which takes no `l_prod`, and with it the program
crashes at start-up. In this fork, Word.py takes `l_prod` as the 4th argument (default 50) and
uses it for length noise, the same way `Agent.guess_by_margin` does in the development code.
**If the original development Word.py turns up, replace this file.** Tests show this
reconstruction is not what drives the main results: swapping the length rule back changes
nothing on the same seeds.

## 3. 2026 maintenance (no change to results)

- `is` comparisons with numbers and strings replaced by `==`. Newer Python warns about these, and they relied on an implementation detail.
- The menu starts only when `Game_fns.py` is run directly, so the modules can be imported by scripts.
- graphics.py opens Tk only when a window is first needed. Simulations now run on machines with no display and no Tk, such as clusters.
- `count_near_splits` now counts agents that really have two or more variants of a vowel. Before, it counted almost every agent. This affects the report only.
- The CROSS-CAT diagnostic is off by default (`Agent.CROSS_CAT_DIAG`, or `run_voss.py --diagnostics`).
- New: `run_voss.py`, a command-line runner with presets, an armchair on/off/both switch, per-step logging of vowel centres, and seeds. Also `tools/`: plotting, parameter sweep, analysis.

A same-seed run gives identical results before and after these changes.

## 3b. Proximity-conflict switches (added 2026-12-17, off by default)

In the code since 2017, children's conflict resolution and functional-load re-weighting
(paper section 5.2, Diffuse steps 6–7) were commented out, and the merge/shift split was
hard-coded. They are now parameters in `Game_fns`:

| parameter | default | meaning |
|---|---|---|
| `child_conflicts` | False | after each word, a child re-weights its phones, settles proximity conflicts and re-weights again (the commented-out code, restored as it was) |
| `reweigh` | False | re-weight phones by functional load after each word, without conflict resolution |
| `merge_chance` | 49 | when weights differ: 0 = always absorb (merging only), 100 = always shift (shifting only), 49 = about 50/50. Equal weights always merge at the midpoint. |

With the defaults, results are identical to before (verified on the same seed, in normal and armchair mode).
Note: any proximity add-on of 0 or less disables shifting and absorbing (`Agent.settle`), not about −4 as the PDF says.

## 4. Things worth knowing when reading old results

- **"Cycles" are not generations.** `charon` adds one to the cycle counter whenever the oldest
  cohort dies and the next one is a year from death. After the first lifespan, that happens
  **every step**. So with lifespan 40:
  - 1 cycle is 40 steps,
  - 10 cycles (Danish Fig 7) is about 50 steps, or 1.25 lifespans,
  - 20 cycles (Spanish Fig 6) is about 60 steps, or 1.5 lifespans,
  - 100 cycles (Welsh) is about 140 steps, or 3.5 lifespans.

  This is a large part of why published runs show little change "over generations". Use
  `run_voss.py --generations N` for N full lifespans.
- **Crowding (`prox`) only acts in armchair mode**, and only for babies. It needs
  weight + prox > perception to fire, so at prox −1 (all published runs) it never fires.
- **Long/short contrasts erode in both versions.** Short vowels lengthen and long vowels shorten.
- **Population** with the defaults (150 ancestors, growth 0.03, lifespan 40) levels off at
  about 195 agents, because the number of babies per step is rounded down. For a large
  population that stays the same size, set `growth_rate` ≈ 1 / (lifespan − 1). For example,
  `--set anc_group_size=2000 growth_rate=0.0257` holds at about 1,900 agents.

Details and the runs behind these points: [UPDATE_AND_PARAMETER_CHECKS_2026-12.md](UPDATE_AND_PARAMETER_CHECKS_2026-12.md).
