import time
import threading
import numpy as np

def waveform_to_powerspec(waveform, sec, fs):
    if len(waveform) < fs * sec:
        waveform = np.pad(waveform, (0, fs * sec - len(waveform)), 'constant') # pad with zeros
    elif len(waveform) > fs * sec:
        waveform = waveform[:fs * sec] # truncate

    X = waveform
    N = len(X)
    f = np.fft.rfftfreq(N, 1/fs) # frequency bins
    Y = np.fft.rfft(X)
    pow_spec = np.abs(Y)**2 / N**2 # power spectrum
    
    return pow_spec, f

def extract_relevant_frequencies(pow_spec, f):
    target_freqs = np.arange(8, 16, 1) # target frequencies from 8 to 15 Hz
    target_freqs_indices = np.array([np.where(f == freq)[0][0] for freq in target_freqs])
    target_pow_spec = pow_spec[target_freqs_indices]

    return target_pow_spec, f[target_freqs_indices]

def powerspec_to_probability(pow_spec, f):
    total_power = np.sum(pow_spec)
    prob = pow_spec / total_power

    return prob

def calculate_entropy(probabilities):
    p = probabilities[probabilities > 0]  # Remove zero probabilities
    p = p / np.sum(p)  # Normalize to sum to 1
    entropy = -np.sum(p * np.log2(p))
    entropy /= np.log2(len(probabilities))  # Normalize entropy to [0, 1]
    return entropy

class AnalyzeModule:
    def __init__(self):
        self.waveform = np.array([])
        self.last_prediction = 0

    def process_data(self, data):
        new_waveform = np.array(data)
        self.waveform = np.concatenate((self.waveform, new_waveform))
        if len(self.waveform) > 750:
            self.waveform = self.waveform[-750:]

        prob, entropy = self.analyze_waveform()
        prediction = self.predict(prob, entropy)

        if prediction != 0 and prediction != self.last_prediction:
            is_new_input = True
        else:
            is_new_input = False
        
        self.last_prediction = prediction
        return prediction, is_new_input, prob, entropy

    def analyze_waveform(self, sec=3, fs=250):

        pow_spec, f = waveform_to_powerspec(self.waveform, sec, fs)
        target_pow_spec, target_f = extract_relevant_frequencies(pow_spec, f)
        probabilities = powerspec_to_probability(target_pow_spec, target_f)
        entropy = calculate_entropy(probabilities)

        return probabilities, entropy
    
    def predict(self, prob, entropy):
        if entropy > 0.5:
            prediction = 0
        else:
            prediction = np.argmax(prob) + 1

        return prediction
        