import numpy as np
import scipy.signal as signal
from scipy.fft import fft, ifft

def fast_kurtogram(x, fs=25600, max_level=5):
    """
    Computes a simplified 1D Fast Kurtogram to find the resonance frequency band.
    Returns the center frequency and bandwidth with highest kurtosis.
    """
    x = np.asarray(x, dtype=np.float64)
    if x.ndim != 1 or len(x) < 4:
        raise ValueError("x must be a 1D signal with at least 4 samples")
    if not np.isfinite(fs) or fs <= 0:
        raise ValueError("fs must be positive and finite")
    if max_level < 1:
        raise ValueError("max_level must be >= 1")

    best_kurt = -np.inf
    best_fc = 0.0
    best_bw = 0.0
    nyq = fs / 2.0

    for level in range(1, max_level + 1):
        num_bands = 2**level
        bw = nyq / num_bands

        for i in range(num_bands):
            fc = bw * i + bw / 2.0
            low = max(1e-3, (fc - bw / 2.0) / nyq)
            high = min(1.0 - 1e-3, (fc + bw / 2.0) / nyq)
            if high <= low + 1e-4:
                continue

            sos = signal.butter(3, [low, high], btype='band', output='sos')
            filtered = signal.sosfilt(sos, x)
            centered = filtered - np.mean(filtered)
            var = float(np.mean(centered**2))
            if not np.isfinite(var) or var <= 1e-12:
                continue
            kurt = float(np.mean(centered**4) / (var**2) - 3.0)

            if np.isfinite(kurt) and kurt > best_kurt:
                best_kurt = kurt
                best_fc = float(fc)
                best_bw = float(bw)

    if not np.isfinite(best_kurt):
        return 0.0, 0.0, 0.0
    return best_fc, best_bw, best_kurt

def design_minimum_phase_fir(num_taps, bands, desired, fs):
    """
    Designs a causal Minimum-Phase FIR filter via homomorphic transformation
    to minimize group delay for edge latency constraints.
    """
    if num_taps < 1:
        raise ValueError("num_taps must be >= 1")
    # 1. Design linear phase prototype
    linear_taps = signal.firls(num_taps * 2 - 1, bands, desired, fs=fs)

    # 2. Homomorphic conversion to minimum phase with dynamic FFT size
    n_fft = max(2048, 1 << (len(linear_taps) * 4 - 1).bit_length())
    fft_taps = fft(linear_taps, n_fft)
    cepstrum = ifft(np.log(np.abs(fft_taps) + 1e-10))

    # 3. Fold cepstrum
    half = n_fft // 2
    cepstrum[1:half] *= 2
    cepstrum[half + 1:] = 0

    # 4. Invert to get minimum phase sequence
    min_phase_taps = np.real(ifft(np.exp(fft(cepstrum))))
    return min_phase_taps[:num_taps]

def autocorr_rpm_estimator(vibration_signal, fs=25600, min_rpm=1500, max_rpm=4000):
    """
    Robust Autocorrelation-based RPM estimation with DC mean removal.
    """
    if not np.isfinite(fs) or fs <= 0:
        raise ValueError("fs must be positive and finite")
    if not (0 < min_rpm < max_rpm):
        raise ValueError("expected 0 < min_rpm < max_rpm")

    x = np.asarray(vibration_signal, dtype=np.float64)
    if x.ndim != 1 or len(x) < 2:
        raise ValueError("vibration_signal must be a 1D array with at least 2 samples")
    x = x - np.mean(x)

    autocorr = signal.correlate(x, x, mode='full')
    autocorr = autocorr[len(x) - 1:]

    min_lag = max(1, int(fs / (max_rpm / 60.0)))
    max_lag = min(len(autocorr), int(fs / (min_rpm / 60.0)) + 1)
    if min_lag >= max_lag:
        raise ValueError(
            f"signal too short ({len(x)} samples) for RPM range [{min_rpm}, {max_rpm}] at fs={fs}"
        )

    peak_lag = int(np.argmax(autocorr[min_lag:max_lag])) + min_lag
    estimated_rpm = (fs / peak_lag) * 60.0
    return float(estimated_rpm)

def causal_stft(x, fs, nperseg=256, noverlap=128):
    """
    True Causal STFT dropping partial frames to prevent lookahead leakage.
    Uses boundary=None and padded=False.
    """
    f, t, Zxx = signal.stft(x, fs=fs, window='hann', nperseg=nperseg, 
                            noverlap=noverlap, boundary=None, padded=False)
    return f, t, np.abs(Zxx)
