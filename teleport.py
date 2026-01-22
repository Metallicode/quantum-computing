from qiskit import QuantumCircuit, QuantumRegister, ClassicalRegister
from qiskit_ibm_runtime import QiskitRuntimeService, SamplerV2 as Sampler
from qiskit.transpiler.preset_passmanagers import generate_preset_pass_manager

# 1. Connect to IBM
service = QiskitRuntimeService(channel="ibm_quantum_platform")

# 2. Find a backend that supports Dynamic Circuits (most modern ones do)
# We specifically ask for a real device (simulator=False)
backend = service.least_busy(operational=True, simulator=False)
print(f"Teleporting on machine: {backend.name}")

# 3. Build the Circuit (Same logic as before)
q = QuantumRegister(3, name="q")
# We need separate classical registers to make the output easy to read
c_source = ClassicalRegister(1, name="c_source")
c_alice  = ClassicalRegister(1, name="c_alice")
c_bob    = ClassicalRegister(1, name="c_bob")

qc = QuantumCircuit(q, c_source, c_alice, c_bob)

# -- Step 1: Payload (Set Qubit 0 to '1') --
qc.x(0)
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
# This happens in real-time on the chip control electronics!
with qc.if_test((c_alice, 1)):
    qc.x(2)
with qc.if_test((c_source, 1)):
    qc.z(2)

# -- Step 6: Final Measurement --
qc.measure(2, c_bob)

# 4. Transpile for the specific hardware
# We set optimization_level=1 to keep the circuit logic intact
print("Transpiling circuit (mapping to physical qubits)...")
pm = generate_preset_pass_manager(backend=backend, optimization_level=1)
isa_circuit = pm.run(qc)

# 5. Run the Job
print("Submitting job to the queue...")
sampler = Sampler(backend)
job = sampler.run([isa_circuit])
print(f"Job ID: {job.job_id()}")

# 6. Get Results
result = job.result()
# The results for separate registers are stored in 'data' by register name
data = result[0].data

# We want to see if Bob (c_bob) successfully became '1'
# counts() returns a dictionary of results
bob_counts = data.c_bob.get_counts()
print("\n--- Teleportation Results ---")
print(f"Did Bob receive the bit '1'? {bob_counts}")

# Let's also see the full detail to understand the noise
# This part is a bit trickier to reconstruct with separate registers, 
# but looking at Bob's register is the key metric.
success_count = bob_counts.get('1', 0)
total_shots = sum(bob_counts.values())
print(f"Success Rate: {success_count}/{total_shots} ({success_count/total_shots:.1%})")
