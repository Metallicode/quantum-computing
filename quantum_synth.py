import numpy as np
import wave
import struct
from qiskit import QuantumCircuit
from qiskit_aer import AerSimulator
from qiskit.compiler import transpile

# --- CONFIGURATION ---
SAMPLE_RATE = 44100
DURATION = 2.0
FREQ = 110.0         # Low A (Bass note)
WAVETABLE_SIZE = 128 

# --- NEW QUANTUM PARAMETERS ---
# Try changing these! 
# TIMBRE (0.0 to 3.0): Adds harmonics (Like an FM synthesis knob)
TIMBRE_VAL = 1.8  
# FEEDBACK (0.0 to 3.0): Adds grit/distortion via Q2 rotation
FEEDBACK_VAL = 2.5 

print("--- 3-Qubit Quantum FM Synth ---")
print(f"Timbre: {TIMBRE_VAL} | Feedback: {FEEDBACK_VAL}")

def get_3qubit_amplitude(phase_angle):
    # We now use 3 Qubits
    qc = QuantumCircuit(3, 1)
    
    # 1. THE OSCILLATOR (Q0)
    # The heartbeat of the sound
    qc.h(0)
    qc.p(phase_angle, 0)
    
    # 2. THE MODULATOR (Q1)
    # Entangle Q0 with Q1
    qc.cx(0, 1)
    # 'TIMBRE_VAL' rotates Q1. If Timbre is 0, Q1 does nothing.
    # As we increase it, Q1 starts interfering more with the state.
    qc.ry(phase_angle * TIMBRE_VAL, 1)
    
    # 3. THE CRUNCH (Q2)
    # A "Toffoli" gate (ccx): Q2 flips ONLY if Q0 AND Q1 are 1.
    # This creates sharp edges in the waveform (Distortion).
    qc.ccx(0, 1, 2)
    
    # Apply the 'FEEDBACK' parameter to Q2
    qc.rx(phase_angle * FEEDBACK_VAL, 2)
    
    # Measure Qubit 2 (The final output)
    qc.measure(2, 0)
    
    # --- SIMULATION ---
    sim = AerSimulator()
    # We reduce shots to 512 to add more "Quantum Noise" (Grit)
    t_qc = transpile(qc, sim)
    result = sim.run(t_qc, shots=512).result()
    
    prob_1 = result.get_counts().get('1', 0) / 512
    return prob_1

# --- GENERATE WAVETABLE ---
print("Calculating Complex Quantum Waveform...")
wavetable = []

for i in range(WAVETABLE_SIZE):
    angle = (i / WAVETABLE_SIZE) * 2 * np.pi
    
    # Get the complex interaction
    amp = get_3qubit_amplitude(angle)
    
    # Center (0..1 -> -1..1) and amplify slightly
    centered_amp = (amp * 2) - 1
    wavetable.append(centered_amp)
    
    if i % 10 == 0: print(f"{i}/{WAVETABLE_SIZE}", end="\r")

# --- SAVE AUDIO ---
output_file = "quantum_fm_bass.wav"
total_samples = int(SAMPLE_RATE * DURATION)
audio_data = []
step_size = FREQ * WAVETABLE_SIZE / SAMPLE_RATE
index = 0.0

for _ in range(total_samples):
    idx_int = int(index)
    val = wavetable[idx_int % WAVETABLE_SIZE]
    
    # Add a simple classical volume envelope (fade out)
    # so it doesn't click at the end
    volume_envelope = 1.0 - (_ / total_samples)
    
    sample_int = int(val * 32000 * volume_envelope)
    audio_data.append(struct.pack('<h', sample_int))
    index += step_size

with wave.open(output_file, 'w') as f:
    f.setnchannels(1)
    f.setsampwidth(2)
    f.setframerate(SAMPLE_RATE)
    f.writeframes(b''.join(audio_data))

print(f"\nSaved to {output_file}")
