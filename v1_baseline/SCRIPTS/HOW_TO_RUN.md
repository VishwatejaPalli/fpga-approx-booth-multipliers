# How to Run All 7 Vivado Projects (Windows 11 + Vivado 2026.1)

This guide explains how to run the simulation, SAIF capture, accuracy calculation, synthesis, place-and-route, and result aggregation on **Windows 11** with **Vivado 2026.1**.

---

## Prerequisites

1. **Vivado 2026.1** installed at `C:\AMDDesignTools\2026.1\Vivado\bin\vivado.bat`.
2. **Python 3** (`python` in `PATH`) for `calculate_metrics.py` and `aggregate_results.py`.
3. *(Optional)* Install `openpyxl` if you also want Excel (`.xlsx`) output in `summary/`:
   ```powershell
   python -m pip install openpyxl
   ```

---

## Option A: Run All 7 Projects Sequentially (Recommended)

Open **PowerShell** in `c:\Users\palli\Music\ABM_Vivado_Projects` and run:

```powershell
powershell -ExecutionPolicy Bypass -File .\run_all_sequential.ps1
```

> **Note:** `-ExecutionPolicy Bypass` is needed because Windows PowerShell blocks `.ps1` scripts by default.

This script will:
1. Run `vivado.bat -mode batch -source create_and_run.tcl` for each of the 7 projects (`ABM_16x16_F14`, `F16`, `F18`, `F20`, `ABM_32x32_F30`, `F40`, `F50`).
2. Automatically run `python aggregate_results.py` at the end.

*(Expect ~8–10 minutes per 16×16 project, and longer for 32×32 projects.)*

---

## Option B: Run a Single Project Manually

To run one project (for example, `ABM_32x32_F30`):

```powershell
cd c:\Users\palli\Music\ABM_Vivado_Projects\ABM_32x32_F30
& 'C:\AMDDesignTools\2026.1\Vivado\bin\vivado.bat' -mode batch -source create_and_run.tcl -log ABM_32x32_F30.log -journal ABM_32x32_F30.jou
```

After running the projects you want, aggregate the results from the root folder:

```powershell
cd c:\Users\palli\Music\ABM_Vivado_Projects
python aggregate_results.py
```

---

## Where to Find Results

- **Per-project reports:** `<project>\reports\`
  - `<project>_accuracy.csv` (exact matches, MAE/MED, MSE, RMSE, NMED, MRED, PRED >2%)
  - `<project>_post_synth_utilization.rpt`, `<project>_post_synth_io_paths.rpt`, `<project>_post_synth_power_saif.rpt`
  - `<project>_post_route_utilization.rpt`, `<project>_post_route_io_paths.rpt`, `<project>_post_route_power_saif.rpt`
  - `*_saif_unmatched.rpt` and `*_switching_activity.rpt` (for SAIF coverage auditing)
- **Per-project simulation files:** `<project>\sim\sim_results.csv` and `<project>\sim\<project>.saif`
- **Combined summary:** `summary\`
  - `summary\all_configurations_summary.csv`
  - `summary\all_configurations_summary.xlsx` *(if `openpyxl` is installed)*
  - `summary\*.png` *(plots separated by 16×16 and 32×32)*
