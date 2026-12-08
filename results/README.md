Metrics JSON for every run in docs/UPDATE_AND_PARAMETER_CHECKS_2026-12.md.
- sweep/: parameter checks (current code, Spanish, num_repeats 20, 100 ancestors), seeds 1 and 2
- compare/: archive code (arch_*) and single-change variants of the current code (varW Word length noise, varL length matching, varS no shuffle, varH archive homophone check)
- base/: current-code runs at its own defaults (dev_*, mod_* = after modernization, identical), and archive defaults (arch_default)
Tables: *_table.txt (made with tools/analyze.py <dir>).
