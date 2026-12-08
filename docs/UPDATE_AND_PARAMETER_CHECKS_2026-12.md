# VoSS fork: update and parameter checks (December 2026)

## What this branch is

| Branch | Contents |
|---|---|
| `master`, `archive-2019-public` | Public VoSS as of 2019-03-08 (Language-Science-Models-Lab/voss `e83754b`), unchanged. The upstream repo is the archive and was not touched. |
| `update-2026` | The lab's current development code (project upload `VoSS-development-main`), then the fixes below. |

Commits on `update-2026`, in order:

1. **Import current development version.** Agent, Convention, Game_fns and Phoneme from the upload, plus the new ipa.py. This adds `l_prod`/`l_perc` (the `lenprod`/`lenperc` commands), the homophone-check fix in `Agent.no_homo`, the word shuffle in `sample_agent_words` and the CROSS-CAT diagnostic.
2. **Word.py: accept `l_prod` (reconstruction).** The development code calls `Word.Word(onset, nucleus, coda, l_prod, percept, pn)`. The only Word.py available is the public one, which is also the copy uploaded on 2026-12-07, and with it the program crashes at start-up. `l_prod` was added as the 4th argument and used for length noise the same way the development `Agent.guess_by_margin` uses it. Replace the file if the original development Word.py turns up. The checks below show this choice does not drive the main results.
3. **Modernize (Python 3.12–3.14).** `is` comparisons with literals were changed to `==`, and the menu was put behind a `__main__` guard. A same-seed run gives **identical** results before and after.
4. **Near-split report fix (report only).**
5. **Headless tools** (`tools/`) and an on/off switch `Agent.CROSS_CAT_DIAG` for the diagnostic print. The switch has no effect on results, verified on a same-seed run.

## How the checks were run

`tools/run_headless.py` runs one seeded simulation under `xvfb-run`, with no menu and no clicks, and writes metrics as JSON:

- `disp`: mean ERB distance of word prototypes from the base convention
- `qual`: words whose majority vowel category changed in quality (e.g. u→o)
- `len`: words that only crossed the 200 ms long/short line
- `rep`: mean adult repertoire size
- `|dlen|`: mean length drift in ms

A run is fully reproducible from its seed. The same seed and settings give identical output.

**Sweep baseline:** current defaults (perception 3.0, prox −1, phone 0, noise 0.25, l_prod 50, l_perc 50, 1 cycle, lifespan 40) with Spanish, `num_repeats` 20 (the published runs' value) and 100 ancestors to keep runs about 2 min. There were 23 settings × 2 seeds. The raw tables are in `results/`.

## Results

| Setting | disp s1 / s2 | qual s1 / s2 | rep | Verdict |
|---|---|---|---|---|
| base | 0.64 / 0.48 | 47 / 26 | 8.6 / 6.8 | — |
| **perception 1.0** | 0.08 / 0.08 | **0 / 0** | 11.6 | stable system |
| **perception 0.5** | 0.07 / 0.08 | 1 / 1 | 17.8 | stable, more phones (as intended) |
| noise 0 / 0.5 / 1.0 | 0.75 / 0.62 / 0.65 (s1) | 49 / 48 / 46 | ~9 | **not monotonic**: noise barely matters at perception 3.0 |
| phone radius 1.0 | 0.67 / 0.49 | 47 / 26 | 8.3 | ≈ no effect at perception 3.0 |
| perception 0.5 + phone 1.0 | 0.06 / 0.08 | 1 / 0 | 18.3 | ≈ same as perception 0.5 |
| **"no change" mode** (noise 0, phone 0, prox −1, adapt 0) | 0.75 / 0.67 | **49 / 26** | 9.4 | **vowel changes still happen**, see finding 1 |
| no-change mode + l_prod 0 | identical to the row above | | | l_prod only acts when noise > 0 |
| sapir preset | 0.17 | 1 / 3 | 177 / 137 | perception 0: every token is a new phone, so very slow |
| chomsky preset | 0.09 / 0.10 | 0 / 0 | 11.4 | stable |
| **prox 1.0 (normal mode)** | **identical to base** | | | **prox does nothing outside armchair mode** |
| armchair | 0.31 / 0.24 | 0 / 25 | 12.4 | — |
| **armchair + prox 1.0** | **identical to armchair** | | | crowding never triggers at perception 3.0 (finding 3) |
| length flag off | 0.58 / 0.45 | 49 / 26 | 4.4 | 131 length flips (metric can't tell i from i:) |
| l_prod 10 / 100 | 0.63 / 0.61 (s1) | 48 / 45 | | length drift 35 → 60 ms; length flips 25 → 49 (as intended) |
| l_perc 10 / 100 | 0.60 / 0.58 (s1) | 47 / 47 | 24.6 / 6.0 | narrow length window makes more phones (as intended) |
| adapt 0.1 | 0.60 / 0.52 | 48 / 26 | 9.0 | small effect |
| social 4 | 0.58 / 0.65 | 38 / 63 | 8.4 | prestige is marked "defunct" in Agent; differences are seed noise from extra random draws |
| sampling = vowels | 0.99 / 0.93 | 49 / 26 | | higher disp = coarticulated forms are averaged. Same changes. |

### Finding 1: in the current version, vowel quality changes come from perception 3.0 plus the homophone-check fix, not from noise

- With every noise source off, the Spanish system still loses categories, with the same counts as base: u→o (31 words) on seed 1 and o→u on seed 2. The direction flips with the seed, so it is drift, not a phonetic bias.
- At perception 1.0 or 0.5, the same runs show no quality changes.
- I traced the cause by turning the development changes off one at a time on the same seeds (`results/compare_table.txt`):

| Variant of the current code | qual s1 / s2 |
|---|---|
| current code | 47 / 26 |
| public Word.py length noise instead of the reconstruction | 47 / 26 |
| public 50%-of-length matching instead of l_perc | 47 / 26 |
| no word shuffle | 49 / 26 |
| **public homophone check in `no_homo`** | **0 / 12** |
| public 2019 code, same settings | 0 / 4 |

The development fix in `Agent.no_homo` builds the candidate word with the new phone. The old code rebuilt the same word, so it always rejected cross-category matches. With the fix, a child can file a known word under a different category if no homophone results. With a 3 ERB recognition margin, nearly any vowel qualifies. This is what the CROSS-CAT print traces. The reconstructed Word.py and l_perc are not responsible.

### Finding 2: long/short contrasts erode in both versions

Short vowels lengthen and long vowels shorten in every run (|dlen| 25–110 ms), so many counted "changes" are words crossing the 200 ms line. Archive code, Welsh defaults: 80 of 154 words, all length flips. The public Word.py length noise is lopsided ([l−50, l]) while the public Agent's is symmetric (±25). The coarticulation length rules also have unequal caps (above 75 ms, below 300 ms).

### Finding 3: crowding (prox) is inert at the published and default settings

- In normal mode `prox` is stored but never read. Same-seed runs are identical for prox −1 and 1.0. The only other use, `group_word_protos(radius)`, ignores its radius.
- In armchair mode, `settle_conflicts` runs only for babies, on every matched token. A baby adds a vowel only when nothing is within `perception`, so its vowels are always more than `perception` apart, and they only conflict when weight + prox > perception. Probe counts on Spanish (armchair, 60 ancestors, 5 repeats):

| perception | prox | settle calls | merges | shifts |
|---|---|---|---|---|
| 3.0 | −1 or 1.0 | 0 | 0 | 0 |
| 3.0 | 3.0 | 58 | 32 | 25 |
| 1.0 | 1.0 | 706 | 364 | 322 |
| 0.5 | 1.0 | 38,833 | 15,166 | 12,747 |
| 1.0 or 0.5 | −1 | 0 | 0 | 0 |

With prox −1 no merges happened, because baby vowel weights stayed under 1 (max 0.5). The equal-weight midpoint merge, which runs before the prox check, would need weight > 1.

### Other issues found (not changed, flagged for you)

- `count_near_splits` counted almost every agent (fixed, report only).
- The CROSS-CAT diagnostic prints about 18k lines per step by default. Set `Agent.CROSS_CAT_DIAG = False` for batch runs.
- `Convention.match_proto` still sorts long and short by a fixed 200 ms line, while agents now use `l_perc`.
- The current defaults (perception 3.0, Arrernte, show on) differ from the published runs (perception about 1.0, `num_repeats` 20, prox −1).
- Game_fns called `menu()` when imported (now guarded).

## Reproduce

```
# needs Python 3.9+ with tkinter, and xvfb-run on Linux
xvfb-run -a python3 tools/run_headless.py . out.json 1 '{"lang_fn":"spanish","num_repeats":20,"anc_group_size":100}' out
tools/run_sweep.sh python3
```
