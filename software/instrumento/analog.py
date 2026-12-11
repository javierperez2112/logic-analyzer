"""Nominal conversions of the analog chain (before calibration). Values from DISENO.md."""
import math

ADC_FULL_SCALE_V = 2.0          # MS9280, 2 V mode
# Input divider per channel, chosen with DIP position 2 (SW101/SW201). The micro cannot read
# the DIP: the user tells the software. Nominal factors; calibrate per channel.
DIVIDERS = {"x20": 20.0,                   # DIP ON: 1 Mohm, +-20/10/5/2 V
            "x2": 1949.9 / 999.9}          # DIP OFF: ~1.95 Mohm, +-2/1/0.5/0.2 V
ATTEN = DIVIDERS["x20"]
PGA_GAIN = (1, 2, 4, 10)        # gain code -> PGA gain
PGA_FULL_V = 1.0                # +- at the PGA input for a full-scale ADC
RANGE_V = (20.0, 10.0, 5.0, 2.0)  # +- full scale per gain code with the x20 divider (probe x1)
DAC_LSB_V = 0.0005              # MCP4728, 2.048 V internal reference
AWG_FULL_V = 4.5                # +- output, unloaded
AWG_SLEW_V_PER_S = 113e6        # LMH6643 is 130 V/us; derated so full scale (4.5 V) stops at 4 MHz
ADC_MAX_HZ = 35e6


def ranges(atten=ATTEN):
    """+- full scale of each gain code for a divider factor."""
    return tuple(PGA_FULL_V * atten / g for g in PGA_GAIN)


def gain_code_for_range(volts, atten=ATTEN):
    """Smallest range that holds +-volts (with 1 % slack for the nominal labels)."""
    r = ranges(atten)
    for code in (3, 2, 1, 0):
        if r[code] * 1.03 >= volts:
            return code
    return 0


def offs_code(gain_code, center_v=0.0, atten=ATTEN):
    """MCP4728 code for OFFSx so that `center_v` at the input lands at mid-scale."""
    v_pga = center_v * PGA_GAIN[gain_code] / atten
    offs = (ADC_FULL_SCALE_V / 2 + v_pga) / 2           # V_ADC = 2*OFFS - V_PGA
    return max(0, min(4095, round(offs / DAC_LSB_V)))


def code_to_volts(codes, gain_code, offs_code_, atten=ATTEN):
    """ADC 8-bit codes -> input volts (the chain inverts the signal)."""
    import numpy as np
    v_adc = (np.asarray(codes, dtype=float) + 0.5) * ADC_FULL_SCALE_V / 256
    offs = offs_code_ * DAC_LSB_V
    v_pga = 2 * offs - v_adc
    return v_pga * atten / PGA_GAIN[gain_code]


def volts_to_code(volts, gain_code, offs_code_, atten=ATTEN):
    v_pga = volts * PGA_GAIN[gain_code] / atten
    v_adc = 2 * offs_code_ * DAC_LSB_V - v_pga
    return max(0, min(255, int(math.floor(v_adc / ADC_FULL_SCALE_V * 256))))


def awg_volts_to_code(v):
    """Output volts -> DAC code (differential amplifier, nominal)."""
    import numpy as np
    c = np.rint((np.asarray(v, dtype=float) / AWG_FULL_V + 1) * 127.5)
    return np.clip(c, 0, 255).astype(np.uint8)


def awg_max_amplitude(freq):
    """Largest sine amplitude the output stage can slew at `freq`."""
    if freq <= 0:
        return AWG_FULL_V
    return min(AWG_FULL_V, AWG_SLEW_V_PER_S / (2 * math.pi * freq))
