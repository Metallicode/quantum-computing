from qiskit import QuantumCircuit, QuantumRegister, ClassicalRegister
from qiskit_ibm_runtime import QiskitRuntimeService, SamplerV2 as Sampler
from qiskit.transpiler.preset_passmanagers import generate_preset_pass_manager

# 1. Connect
service = QiskitRuntimeService(channel="ibm_quantum_platform")
backend = service.least_busy(operational=True, simulator=False)
print(f"Teleporting 'Superposition' on machine: {backend.name}")

# 2. Build Circuit
q = QuantumRegister(3, name="q")
c_source = ClassicalRegister(1, name="c_source")
c_alice  = ClassicalRegister(1, name="c_alice")
c_bob    = ClassicalRegister(1, name="c_bob")
qc = QuantumCircuit(q, c_source, c_alice, c_bob)

# -- Step 1: Payload (Create Superposition) --
# CHANGED: We use H instead of X. The message is now "Half 0, Half 1"
qc.h(0) 
qc.barrier()

# -- Step 2: Entanglement --
qc.h(1)
qc.cx(1, 2)
qc.barrier()

# -- Step 3: Alice's Operations --
qc.cx(0, 1)
qc.h(0)
qc.barrier()

# -- Step 4: Mid-Circuit Measurement --
qc.measure(0, c_source)
qc.measure(1, c_alice)
qc.barrier()

# -- Step 5: Feed Forward (Dynamic Correction) --
with qc.if_test((c_alice, 1)):
    qc.x(2)
with qc.if_test((c_source, 1)):
    qc.z(2)

# -- Step 6: Verification --
# CHANGED: We add an H gate before measuring.
# If Bob really has the Superposition, this H will convert it back to '0'.
qc.h(2) 
qc.measure(2, c_bob)

# 3. Run
print("Submitting job...")
pm = generate_preset_pass_manager(backend=backend, optimization_level=1)
isa_circuit = pm.run(qc)
sampler = Sampler(backend)
job = sampler.run([isa_circuit])
print(f"Job ID: {job.job_id()}")

# 4. Results
result = job.result()
bob_counts = result[0].data.c_bob.get_counts()

print("\n--- Teleportation Results ---")
# We want to see '0' this time!
success_count = bob_counts.get('0', 0)
total_shots = sum(bob_counts.values())
print(f"Did Bob successfully reverse the ghost to '0'? {bob_counts}")
print(f"Success Rate: {success_count}/{total_shots} ({success_count/total_shots:.1%})")
