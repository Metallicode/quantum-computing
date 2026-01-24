import random
from qiskit import QuantumCircuit, QuantumRegister
from qiskit.circuit import Gate
from qiskit_ibm_runtime import QiskitRuntimeService, SamplerV2 as Sampler
from qiskit.transpiler.preset_passmanagers import generate_preset_pass_manager

# ==========================================
# PART 1: THE ADMINISTRATOR (The Black Box)
# ==========================================
def create_black_box_oracle(num_qubits):
    """
    Generates a RANDOM secret and hides it inside a Quantum Gate.
    Returns: 
        1. The secret string (for verification later, NOT for the hacker)
        2. The 'Oracle Gate' object (the black box)
    """
    # 1. Generate a random n-bit string (e.g., "1011")
    # We use random.choice to pick 0 or 1 for each bit
    secret = "".join([random.choice("01") for _ in range(num_qubits)])
    
    # 2. Build the circuit that represents this secret
    # This logic is sealed inside this function.
    oracle_qc = QuantumCircuit(num_qubits + 1)
    
    for index, bit in enumerate(reversed(secret)):
        if bit == '1':
            # Connect input qubit to the helper qubit
            oracle_qc.cx(index, num_qubits) 
            
    # 3. Convert this entire circuit into a single "Gate" instruction
    # The hacker just sees a box labeled "Oracle", not the wires inside.
    oracle_gate = oracle_qc.to_gate()
    oracle_gate.name = "Black_Box_Oracle"
    
    return secret, oracle_gate

# ==========================================
# PART 2: THE HACKER (The Algorithm)
# ==========================================
def run_quantum_attack(oracle_gate, n_qubits):
    """
    The hacker receives the oracle_gate but DOES NOT know the secret.
    """
    print("--- Hacker: Received Black Box. Starting Quantum Attack... ---")
    
    # 1. Build the Attack Circuit
    qc = QuantumCircuit(n_qubits + 1, n_qubits)
    
    # A. Initialization (Superposition)
    qc.h(range(n_qubits))
    
    # B. Helper Qubit Setup (Phase Kickback)
    qc.x(n_qubits)
    qc.h(n_qubits)
    
    qc.barrier()
    
    # C. INSERT THE BLACK BOX
    # We plug our qubits into the unknown gate
    # We append the 'oracle_gate' to qubits [0, 1, ... n]
    qc.append(oracle_gate, range(n_qubits + 1))
    
    qc.barrier()
    
    # D. Interference Reveal
    qc.h(range(n_qubits))
    
    # E. Measure
    qc.measure(range(n_qubits), range(n_qubits))
    
    return qc

# ==========================================
# PART 3: EXECUTION ON REAL HARDWARE
# ==========================================

# 1. Setup
N_BITS = 4
# Admin creates the secret. The 'secret' variable stays here.
real_secret, black_box = create_black_box_oracle(N_BITS)

print(f"ADMIN: Secret generated and locked in Black Box.")
print(f"ADMIN: (Don't look, but it is '{real_secret}')") 
print("-" * 30)

# 2. Hacker runs the attack (Note: we do NOT pass 'real_secret' to this function)
attack_circuit = run_quantum_attack(black_box, N_BITS)

# 3. Connect to IBM
service = QiskitRuntimeService(channel="ibm_quantum_platform")
backend = service.least_busy(operational=True, simulator=False)
print(f"Running on: {backend.name}")

# 4. Transpile & Run
pm = generate_preset_pass_manager(backend=backend, optimization_level=1)
isa_circuit = pm.run(attack_circuit)

sampler = Sampler(backend)
job = sampler.run([isa_circuit])
print(f"Job submitted! ID: {job.job_id()}")

# 5. Reveal
result = job.result()
counts = result[0].data.meas.get_counts()
guessed_secret = max(counts, key=counts.get)

print("\n" + "="*30)
print(f"HACKER'S GUESS: {guessed_secret}")
print(f"ACTUAL SECRET:  {real_secret}")
print("="*30)

if guessed_secret == real_secret:
    print("SUCCESS: The Quantum Computer revealed the unknown variable.")
else:
    print("FAILURE: Noise intervened.")
