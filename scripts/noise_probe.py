"""Reproduce the synthetic noise sweep in the laboratory report, pages 9-10."""
import numpy as np

from audio.noise_reduction import NoiseReducer
from audio.preprocessing import AudioPreprocessor
from models.feature_extraction import MFCCExtractor


def main():
    rate = 16000
    processor = AudioPreprocessor()
    time = np.arange(3 * rate) / rate
    phase = 2 * np.pi * (145 * time + 3 * np.sin(5 * time))
    signal = sum(np.sin(k * phase) / k for k in range(1, 13))
    signal *= 0.6 + 0.3 * np.cos(20 * time)
    signal /= np.std(signal)
    noise = np.random.default_rng(42).standard_normal(len(time))
    reference = None
    print("Nominal_dB  Estimate_dB  Samples  Cosine")
    for ratio in (None, 30, 20, 10, 0):
        mixed = signal if ratio is None else signal + noise * 10 ** (-ratio / 20)
        audio = mixed.astype(np.float32) * 0.12
        estimate = processor.estimate_snr(audio, rate)
        cleaned = processor.preprocess_audio(audio, rate, rate)
        reduced = NoiseReducer().reduce_noise(cleaned, rate)
        features = MFCCExtractor().extract(reduced, rate)
        if reference is None:
            reference = features
        score = (features @ reference) / (np.linalg.norm(features) * np.linalg.norm(reference))
        print(f"{str(ratio):>10}  {estimate:11.2f}  {len(cleaned):7}  {score:.4f}")


if __name__ == "__main__":
    main()
