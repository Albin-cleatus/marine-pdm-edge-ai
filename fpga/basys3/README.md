# Basys 3 fixed-point vibration feature primitive (hardware trial pending)

Board: Digilent Basys 3, Artix-7 XC7A35T-1CPG236C, 100 MHz oscillator.
Pin reference: [Digilent master constraints](https://github.com/Digilent/Basys3/blob/master/Resources/XDC/Basys3_Master.xdc).

This is an independent bounded implementation of the time-domain reduction
underlying the existing Python feature extractor and 400-sample ESP32
streaming accumulator. It neither replaces the floating-point implementations
nor implements the FFT, classifier, radio, sensor interface or machinery
diagnostics. The board test uses synthetic ROM fixtures; never connect an
unconditioned analog sensor or marine equipment to FPGA pins.

## Datapath contract

- Input: signed 16-bit sample count with `sample_valid`. Every valid sample
  at a rising edge is accepted; no output backpressure. A synchronous active-high
  reset discards a partial block and clears held outputs.
- Output: after each 400th accepted sample, `stats_valid` pulses for a cycle
  with signed 25-bit sum, unsigned 39-bit sum of squares, and unsigned 16-bit
  peak absolute count (including 32768). Outputs hold until the next block.
  Inputs can be continuous or contain arbitrary bubbles.
- Bounds: the signed sum is in [-13,107,200, 13,106,800], the maximum square
  sum is 429,496,729,600 and the maximum magnitude is 32,768. No overflow occurs
  for 400 signed 16-bit samples. Host conversion with scale S=4096 counts/unit:
  mean = sum/(400*S), RMS = sqrt(sum_sq/400)/S, peak = peak_count/S, crest factor
  = peak/RMS (zero for a zero block). Division and square root are **host-side**.
  The hardware computes the sufficient statistics exactly, not floating-point
  features. ADC calibration/range and acquisition remain separate design tasks.
- The two synthetic tone fixtures use 25 Hz, a nominal virtual sampling rate of
  1 kHz and amplitudes 0.1 and 1.9, as in the existing firmware. They are rounded
  to integer counts. Actual BIST playback is clocked digitally, not at a measured
  physical sample rate.

## Gate 1 — reproduce the independent regression

From repository root, with Python requirements, Icarus Verilog, and Yosys:

```sh
python -m pip install -r requirements.txt
make -f fpga/Makefile check
```

The generator checks the committed fixtures and expected reductions against
the existing NumPy feature model on the same quantized samples. The RTL
testbench uses independent wide integers to check 3,200 accepted samples,
input bubbles, reset and consecutive blocks. The board wrapper additionally
checks all eight vectors (zero, both rails, impulse, alternating rails, normal
and imbalance tones, seeded random), repeated reset, deliberate corruption
and all-zero/uninitialized-ROM rejection. Technology mapping with Yosys
is a structural check; it is not routed timing or a measured board result.

## Gate 2 — implement and program the correct board

From a fresh clone, with AMD Vivado installed, use:

```sh
vivado -mode batch -source fpga/basys3/build.tcl
vivado -mode batch -source fpga/basys3/program.tcl
```

Before programming review `build/basys3/utilization.rpt`, `timing.rpt`,
`drc.rpt`. Confirm the exact device, 10 ns clock, setup and hold slack,
reviewed timing exceptions and no unexplained critical warnings or ROM
initialization errors. A negative or missing timing path stops the scripted
bitstream generation. Configure the board via USB-JTAG using its lab-approved
power supply. Only the onboard clock, center button and LEDs are used.
The self-test automatically starts after configuration. Press and release the
center button to repeat. Do not program using unrelated hardware.

Acceptance:
- LD4 ON: sticky PASS.
- LD3 ON, LD2–LD0 OFF: eight completed blocks (binary 1000).
- LD5 OFF: no mismatch.
- LD6 blinking: clock heartbeat.

Repeat ten button-reset trials and one power-cycle/reprogram trial. The quick
BIST verifies its eight fixture blocks; it is neither a measured throughput
benchmark nor validation of real vibration measurements.

## Gate 3 — record observed evidence

| Item | Result |
| --- | --- |
| Board/device marking, lab date, operator | Pending |
| Commit, Vivado version, bitstream SHA256 | Pending |
| Routed LUT/FF/BRAM/DSP counts | Pending |
| Setup/hold slack and reviewed DRC/exceptions | Pending |
| PASS and eight completed blocks | Pending |
| Ten reset/repeat trials and power-cycle | Pending |
| Photos or captures (no sensitive asset labels) | Pending |

No Vivado implementation result, physical sensor test or FPGA trial is claimed
until measurements and reports are recorded.
