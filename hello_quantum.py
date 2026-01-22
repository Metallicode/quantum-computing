import os

from qiskit import QuantumCircuit
from qiskit_ibm_runtime import QiskitRuntimeService, SamplerV2 as Sampler
from qiskit.transpiler.preset_passmanagers import generate_preset_pass_manager

from dotenv import load_dotenv
load_dotenv()


Q_API_KEY=os.getenv("Q_API_KEY")
# 1. Authenticate (Only needs to be done once per machine)
# If you run this again later, you can comment out the 'save_account' line.
QiskitRuntimeService.save_account(channel="ibm_quantum_platform", token=Q_API_KEY, overwrite=True)

# 2. Setup the Service and find the least busy computer
service = QiskitRuntimeService()

# We ask for a real quantum computer (simulator=False) that is currently online
backend = service.least_busy(operational=True, simulator=False)
print(f"Build info: Connected to {backend.name}")

# 3. Create the 'Hello World' (Bell State) Circuit
qc = QuantumCircuit(2) # 2 qubits
qc.h(0)                # Hadamard (Superposition)
qc.cx(0, 1)            # CNOT (Entanglement)
qc.measure_all()       # Measure both

# 4. Transpile the circuit for the specific hardware
# This optimizes your circuit to fit the physical layout of the chip
pm = generate_preset_pass_manager(backend=backend, optimization_level=1)
isa_circuit = pm.run(qc)

# 5. Run the job on the real machine
sampler = Sampler(backend)
job = sampler.run([isa_circuit])

print(f"Job submitted! Job ID: {job.job_id()}")
print("Waiting for results (this might take a few minutes due to the queue)...")

# 6. Get and Print Results
result = job.result()
# In SamplerV2, results are organized by 'pub' (Primitive Unified Bit)
# We access the first (and only) result, then the measurement data (c)
pub_result = result[0]
counts = pub_result.data.meas.get_counts()

print("\nReal Quantum Results:")
print(counts)
