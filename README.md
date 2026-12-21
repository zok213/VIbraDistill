# VIbraDistill

Streaming DSP and heterogeneous edge AI bearing-fault diagnosis pipeline combining FPGA hardware acceleration (`Gowin Tang Primer 20K`), an ARM Cortex-M0 safety supervisor (`Sonix SN32F407`), and conformal Remaining Useful Life (RUL) bounds.

## Overview
- **Goal:** Low-latency, deterministic vibration-based bearing fault detection and functional-safety trip handling (`IEC 61508 SIL-2` target, `< 1.0 ms` trip response).
- **Dual-Engine RUL:**
  1. **FPGA Layer (`Gowin Tang Primer 20K`, `GW2A-LV18`):** Single-cycle combinational Q0.15 RUL estimator (`rul_q15`, `32768 -> 0`) from spectral energy delta.
  2. **MCU Layer (`Sonix SN32F407`, ARM Cortex-M0 @ 60 MHz):** `HopACP Q16.16` conformal prediction intervals (`90%` finite-sample coverage) driving safety relay supervision.
- **Reported Hardware Figures:** `2.62 µs` inference latency · `184 mW` power · `102.6 MHz` timing closure (`+0.225 ns` slack).

## Repository Structure
| Path | Description |
| :--- | :--- |
| `core/`, `models/`, `src/` | DSP, distillation, and neural model definitions |
| `embedded/`, `FPGA&MCU/` | Gowin FPGA RTL and Sonix Cortex-M0 firmware |
| `configs/`, `experiments/`, `kaggle/` | Training configs, ablations, and experiment scripts |
| `scripts/`, `tests/`, `test_vectors/` | Verification scripts and golden test vectors |
| `checkpoints/`, `figs/`, `notebooks/` | Saved artifacts, figures, and analysis notebooks |
| `docs/` | Full technical specifications and reports |

## Documentation
- [**Full Technical Specification (Vietnamese)**](docs/TECHNICAL_SPEC_VI.md) — complete datapath diagrams, FSM cycles, fixed-point math, and verification runbook.

## Setup
```bash
pip install -r requirements.txt
pytest tests/
```

## License
See repository license files under `.licenses/` or `LICENSE`.