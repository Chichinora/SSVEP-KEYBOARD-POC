import numpy as np
import matplotlib.pyplot as plt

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

wave_n = np.load('waveforms_single/neutral.npy')

wave_n1 = wave_n[0:500] # 2 sec of neutral
wave_9hz = np.load('waveforms_single/SSVEP_9Hz.npy') # 3 sec of 9Hz
wave_n2 = wave_n[500:1000] # 2 sec of neutral
wave_13hz = np.load('waveforms_single/SSVEP_13Hz.npy') # 3 sec of 13Hz
wave_n3 = wave_n[0:500] # 2 sec of neutral
wave_15hz = np.load('waveforms_single/SSVEP_15Hz.npy') # 3 sec of 15Hz
wave_n4 = wave_n[500:1000] # 2 sec of neutral

waveform = np.concatenate((wave_n1, wave_9hz, wave_n2, wave_13hz, wave_n3, wave_15hz, wave_n4), axis=0)
fs = 250
time_per_analysis = 0.2 # perform analysis every 0.2 sec
n = int(len(waveform) // (fs * time_per_analysis)) # number of analysis

fft_duration = 2 # duration of FFT in seconds

probs = np.zeros((n, 8)) # probabilities for each analysis
powers = np.zeros((n, 8)) # power spectrum for each analysis
entropy = np.zeros((n)) # entropy for each analysis

for i in range(n):
    end_point = int((i + 1) * fs * time_per_analysis)
    start_point = int(end_point - fs * fft_duration)
    if start_point < 0:
        start_point = 0

    waveform_segment = waveform[start_point:end_point]
    powerspec, f = waveform_to_powerspec(waveform_segment, fft_duration, fs)
    powerspec, f = extract_relevant_frequencies(powerspec, f)
    p = powerspec_to_probability(powerspec, f)
    ent = calculate_entropy(p)

    probs[i] = p
    entropy[i] = ent
    powers[i] = powerspec


# bar graph for probability of one specific frequency over time

plt.figure(1, figsize=(21, 6))
cnt = 0
for target_freq in [9, 13, 15]:
    cnt += 1
    plt.subplot(1, 3, cnt)

    target_freq_index = np.where(f == target_freq)[0][0]
    print(target_freq_index)

    plt.xlabel('Time (s)')
    plt.ylabel('Probability')
    plt.title(f'Prob. of {target_freq} Hz over time')

    plt.xlim(0, n * time_per_analysis)
    plt.ylim(0, 1)
    plt.grid()
    plt.plot(np.arange(0, n * time_per_analysis, time_per_analysis), probs[:, target_freq_index], color='blue')

plt.figure(2, figsize=(20, 4))
cnt = 0
for target_freq in [8, 10, 11, 12, 14]:
    cnt += 1
    plt.subplot(1, 5, cnt)

    target_freq_index = np.where(f == target_freq)[0][0]
    print(target_freq_index)

    plt.xlabel('Time (s)')
    plt.ylabel('Probability')
    plt.title(f'Prob. of {target_freq} Hz over time')

    plt.xlim(0, n * time_per_analysis)
    plt.ylim(0, 1)
    plt.grid()
    plt.plot(np.arange(0, n * time_per_analysis, time_per_analysis), probs[:, target_freq_index], color='green')

plt.figure(3)
plt.xlabel('Time (s)')
plt.ylabel('Entropy')
plt.title('Entropy over time')

plt.xlim(0, n * time_per_analysis)
plt.ylim(0, 1)
plt.grid()
plt.plot(np.arange(0, n * time_per_analysis, time_per_analysis), entropy, color='red')
plt.show()


