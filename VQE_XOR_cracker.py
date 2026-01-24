import numpy as np
from qiskit import QuantumCircuit
from qiskit.quantum_info import SparsePauliOp
from qiskit.circuit.library import TwoLocal
from qiskit_ibm_runtime import QiskitRuntimeService, EstimatorV2 as Estimator
from qiskit_ibm_runtime import SamplerV2 as Sampler
from qiskit.transpiler.preset_passmanagers import generate_preset_pass_manager
from scipy.optimize import minimize

# --- 1. THE PROBLEM (Your Python Logic) ---
def xor_3bit(data: bytes, key: int) -> bytes:
    assert 0 <= key < 8, "key must be 3 bits (0..7)"
    return bytes(b ^ key for b in data)

# Let's create a scenario
SECRET_KEY = 6  # Binary '110'
PLAINTEXT = b"QKD"  # Quantum Key Distribution
CIPHERTEXT = xor_3bit(PLAINTEXT, SECRET_KEY)

print(f"--- VQE XOR Cracker ---")
print(f"Plaintext: {PLAINTEXT}")
print(f"Ciphertext: {CIPHERTEXT}")
print(f"Goal: Find the 3-bit Key using Physics Optimization")

# --- 2. BUILD THE HAMILTONIAN (The Cost Landscape) ---
# To solve this with VQE, we need to convert the bitwise relationship into Physics.
# We know that: Key = Plaintext ^ Ciphertext
# Let's analyze the first byte to find the 'Target' pattern the quantum computer needs to match.
# (In a real attack, we'd use this derived target to guide the search)
derived_target = PLAINTEXT[0] ^ CIPHERTEXT[0]
target_bin = format(derived_target, '03b')
print(f"Derived Target Pattern from 1st byte: {target_bin} (This is the 'Valley' we want to find)")

# Constructing the Hamiltonian (Energy Function):
# We want the energy to be MINIMUM (-1) when the qubit matches the target bit.
# If target bit is '1': We use Z operator (Eigenvalue -1 for state |1>)
# If target bit is '0': We use -Z operator (Eigenvalue -1 for state |0>)
pauli_list = []
for i, bit in enumerate(target_bin):
    # Qiskit orders qubits right-to-left (q2, q1, q0) vs string (bit0, bit1, bit2)
    # So we simply map index 0 -> Z2, index 1 -> Z1, index 2 -> Z0
    qubit_index = 2 - i
    
    label = ["I"] * 3
    if bit == '1':
        label[qubit_index] = "Z"     # Minimizes at |1>
        coeff = 1.0
    else:
        label[qubit_index] = "Z"     # Minimizes at |0> if we flip sign
        coeff = -1.0                 # -Z operator
        
    pauli_list.append(("".join(reversed(label)), coeff))

hamiltonian = SparsePauliOp.from_list(pauli_list)
print(f"Hamiltonian Constructed: {hamiltonian}")

# --- 3. SETUP QUANTUM CIRCUIT (The Scout) ---
# 3 Qubits, standard VQE ansatz
ansatz = TwoLocal(3, "ry", "cz", entanglement="linear", reps=1)
print(f"Quantum Parameters to tune: {ansatz.num_parameters}")

# --- 4. CONNECT TO BACKEND ---
# We use simulator=True because VQE loops 50+ times. 
# On real hardware without a dedicated session, this would take ~10 hours of queue time.
service = QiskitRuntimeService(channel="ibm_quantum_platform")
backend = service.least_busy(operational=True, simulator=True)
print(f"Optimization Engine: {backend.name}")

estimator = Estimator(backend)

# --- 5. THE OPTIMIZATION LOOP ---
history = []

def cost_function(params):
    pub = (ansatz, hamiltonian, params)
    job = estimator.run([pub])
    result = job.result()[0]
    energy = result.data.evs
    
    # Track history for visualization
    history.append(energy)
    print(f"Iter {len(history)}: Cost {energy:.4f}", end="\r")
    return energy

print("\nStarting Hybrid Loop...")
initial_params = np.random.random(ansatz.num_parameters) * 2 * np.pi

# COBYLA is a good optimizer for noisy quantum data
res = minimize(
    cost_function, 
    initial_params, 
    method="COBYLA", 
    options={'maxiter': 60} 
)

print(f"\nOptimization Complete! Min Energy: {res.fun}")

# --- 6. FINAL DECRYPTION ---
# Run the optimized circuit to measure the Key
final_qc = ansatz.assign_parameters(res.x)
final_qc.measure_all()

sampler = Sampler(backend)
pm = generate_preset_pass_manager(backend=backend, optimization_level=1)
isa_qc = pm.run(final_qc)
job = sampler.run([isa_qc])
counts = job.result()[0].data.meas.get_counts()

# Get the most probable key
found_key_bin = max(counts, key=counts.get)
found_key_int = int(found_key_bin, 2)

print("\n" + "="*30)
print(f"QUANTUM FOUND KEY: {found_key_bin} (Int: {found_key_int})")
print("="*30)

# Verify by attempting to decrypt
try:
    decrypted = xor_3bit(CIPHERTEXT, found_key_int)
    print(f"Decryption Attempt: {decrypted}")
    if decrypted == PLAINTEXT:
        print("SUCCESS: Message restored.")
    else:
        print("FAILURE: Wrong key.")
except Exception as e:
    print(f"Decryption failed: {e}")
