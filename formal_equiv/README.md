# Formal Verification Track (`formal_equiv/`)

Standalone **Yosys + SymbiYosys + Bitwuzla/Z3** formal verification track — completely isolated from `v1_baseline/`, `v2/`, `COMPARATIVE_MULTIPLIERS/`, `docs/01–16`, `IMPROVEMENT_PLAN.md`, and `REPORT/PPT/`.

## Quick Links
- **Final Report:** [formal_verification_report.md](../formal_equiv/reports/formal_verification_report.md)
- **Implementation Plan:** [IMPLEMENTATION_PLAN.md](../formal_equiv/IMPLEMENTATION_PLAN.md)
- **Proof Ledger (69 runs):** [formal_summary.csv](../formal_equiv/results/formal_summary.csv)
- **`ZERO_A` Counterexamples:** [zero_a_counterexamples.csv](../formal_equiv/results/zero_a_counterexamples.csv)

## Toolchain Installed (Outside Repo)
- Location: `C:\Users\palli\oss-cad-suite\`
- Release: `YosysHQ/oss-cad-suite-build` `2026-12-26` (`oss-cad-suite-windows-x64-20261226.tgz`, SHA-256 `2ab8f96e3f2e6c9f33c4721893311ac176f6d8b95cfde5d63830799571669d09`)
- Versions: `Yosys 0.72+120`, `EQY v0.72`, `SBY v0.72`, `Z3 4.15.5`, `Bitwuzla 0.9.1`

## Re-Run Commands
```powershell
python formal_equiv\scripts\run_formal_suite.py --stage F1
python formal_equiv\scripts\run_formal_suite.py --stage F23
python formal_equiv\scripts\run_remaining_formal.py
python formal_equiv\scripts\run_f4b_atomic.py
```
*(Each script activates `C:\Users\palli\oss-cad-suite\bin` only inside its subprocess environment — no global PATH changes.)*
