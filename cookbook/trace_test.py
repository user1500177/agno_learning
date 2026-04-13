import os
import time
from phoenix.otel import register
from loguru import logger

# 1. Setup gRPC OTLP Endpoint
os.environ["OTEL_EXPORTER_OTLP_ENDPOINT"] = "http://localhost:4317"

logger.info("Registering tracer for project 'trace-verification'...")
tracer_provider = register(
  project_name="trace-verification",
)

# 2. Get the tracer from the provider
tracer = tracer_provider.get_tracer(__name__)

# 3. Define a traceable function using OpenInference decorator
@tracer.chain
def my_traceable_function(input_text: str) -> str:
    logger.info(f"Processing input: {input_text}")
    # Simulating work
    time.sleep(0.5)
    return f"Processed: {input_text}"

if __name__ == "__main__":
    print("\n--- ARIZE PHOENIX TRACE TEST ---")
    print("Sending a trace to http://localhost:4317 (gRPC)...")
    
    result = my_traceable_function("Verify Phoenix Tracing Works")
    
    print(f"Result: {result}")
    print("\nSUCCESS: Execution complete.")
    print("CHECK YOUR PHOENIX UI: http://localhost:6006")
    print("Under project 'trace-verification', you should see an entry for 'my_traceable_function'.")
    print("--------------------------------\n")
