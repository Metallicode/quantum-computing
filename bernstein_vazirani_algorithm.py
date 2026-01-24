from qiskit import QuantumCircuit, QuantumRegister, ClassicalRegister
from qiskit_ibm_runtime import QiskitRuntimeService, SamplerV2 as Sampler
from qiskit.transpiler.preset_passmanagers import generate_preset_pass_manager

# 1. Connect and Find Machine
service = QiskitRuntimeService(channel="ibm_quantum_platform")
backend = service.least_busy(operational=True, simulator=False)
print(f"Running Magic Box (BV) on: {backend.name}")

# --- SETUP ---
secret_number = "101"  # You can change this to "1101" etc.
n = len(secret_number)

# We need n qubits for the answer + 1 helper qubit
qc = QuantumCircuit(n+1, n)

# --- STEP 1: INITIALIZATION ---
# All input qubits to Superposition (H)
qc.h(range(n))

# Helper qubit to state |-> (X then H)
# This prepares it for "Phase Kickback"
qc.x(n)
qc.h(n)
qc.barrier()

# --- STEP 2: THE ORACLE (The "Black Box") ---
# We build the box based on the secret number.
# In a real scenario, this part is hidden from the user.
for index, bit in enumerate(reversed(secret_number)):
    if bit == '1':
        qc.cx(index, n) # CNOT from Input to Helper
qc.barrier()

# --- STEP 3: INTERFERENCE REVEAL ---
# "Translate" the phase changes back into bit flips
qc.h(range(n))
qc.barrier()

# --- STEP 4: MEASURE ---
# We only measure the input qubits (0 to n-1)
qc.measure(range(n), range(n))

# 2. Transpile
print(f"Secret Number is: {secret_number}")
print("Transpiling...")
pm = generate_preset_pass_manager(backend=backend, optimization_level=1)
isa_circuit = pm.run(qc)

# 3. Run
print("Submitting to Quantum Computer...")
sampler = Sampler(backend)
job = sampler.run([isa_circuit])
print(f"Job ID: {job.job_id()}")

# 4. Results
result = job.result()
counts = result[0].data.meas.get_counts()

# 5. Analysis
print("\n--- Bernstein-Vazirani Results ---")
# Check if the most frequent result matches our secret
most_frequent = max(counts, key=counts.get)
total_shots = sum(counts.values())
success_rate = counts[most_frequent] / total_shots

print(f"Top Result: {most_frequent}")
print(f"Did we find the secret '{secret_number}'? {most_frequent == secret_number}")
print(f"Confidence: {success_rate:.1%}")
print("\nFull Data:", counts)
