from qiskit import QuantumCircuit
from qiskit.circuit.library import GroverOperator, MCMT, ZGate
from qiskit.quantum_info import Operator
from qiskit_ibm_runtime import QiskitRuntimeService, SamplerV2 as Sampler
from qiskit.transpiler.preset_passmanagers import generate_preset_pass_manager


import itertools

# This is our "Nano Hash" logic
# It represents a scramble: Input XOR '11'
def nano_hash(input_bits):
    return input_bits ^ 0b11  # Simple bitwise XOR

# We want to find which input produces the hash '0' (00)
TARGET_HASH = 0 

print("--- Classical Hacker ---")
# Check all 4 possibilities (00, 01, 10, 11)
for i in range(4):
    result = nano_hash(i)
    print(f"Checking input {i:02b}... Hash: {result:02b}")
    if result == TARGET_HASH:
        print(f"CRACKED! Input {i:02b} produces the target hash.")
        break



# --- 1. DEFINE THE PROBLEM ---
# We want to find the input '11' (State |11>)
# In Grover's terms, our Oracle marks '11' by flipping its phase.
# This mimics finding the preimage of a hash.

def create_oracle():
    """
    The Black Box. 
    It 'checks' if the input matches the secret logic.
    For state |11>, it applies a Z-phase shift.
    """
    oracle = QuantumCircuit(2)
    # A Controlled-Z gate flips the phase ONLY if input is |11>
    oracle.cz(0, 1)
    oracle.name = "Hash_Oracle"
    return oracle

# --- 2. BUILD GROVER'S CIRCUIT ---
# Grover's algorithm has a fixed structure: 
# H-gates -> Oracle -> Diffuser -> Measure

qc = QuantumCircuit(2)

# A. Initialization (Superposition of all 4 states)
qc.h([0, 1])

# B. The Oracle (The Hash Check)
oracle = create_oracle()
qc.append(oracle, [0, 1])

# C. The Diffuser (Amplification)
# This is a standard block that makes the correct answer 'pop out'
# It effectively reflects probability around the average.
qc.h([0, 1])
qc.z([0, 1])
qc.cz(0, 1)
qc.h([0, 1])

# D. Measure
qc.measure_all()

print("--- Quantum Circuit Built ---")
print("This circuit tests ALL inputs simultaneously.")

# --- 3. RUN ON REAL HARDWARE ---
service = QiskitRuntimeService(channel="ibm_quantum_platform")
backend = service.least_busy(operational=True, simulator=False)
print(f"Deploying to Quantum Processor: {backend.name}")

# Transpile
pm = generate_preset_pass_manager(backend=backend, optimization_level=1)
isa_circuit = pm.run(qc)

# Run
sampler = Sampler(backend)
job = sampler.run([isa_circuit])
print(f"Job ID: {job.job_id()}")

# --- 4. RESULTS ---
result = job.result()
counts = result[0].data.meas.get_counts()

print("\n--- Cracking Results ---")
print(f"Raw Counts: {counts}")

# Ideally, '11' should be the highest bar
most_likely = max(counts, key=counts.get)
confidence = counts[most_likely] / sum(counts.values())

print(f"The Quantum Computer believes the input was: {most_likely}")
print(f"Probability: {confidence:.1%}")
