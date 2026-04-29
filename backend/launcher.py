import os
import subprocess
import sys

# The Smart Launcher
# Resolves Protobuf and version conflicts automatically
def launch():
    print("Stabilizing Expert AI Environment...")
    
    # Bypass Protobuf version check which causes crashes on Windows with mixed AI libraries
    os.environ["TEMPORARY_DISABLE_PROTOBUF_VERSION_CHECK"] = "1"
    os.environ["PROTOCOL_BUFFERS_PYTHON_IMPLEMENTATION"] = "python"
    
    print("Starting CropWise Backend Server...")
    try:
        # Run main.py as a subprocess
        # We use sys.executable to ensure the same Python environment is used
        subprocess.run([sys.executable, "main.py"], check=True)
    except KeyboardInterrupt:
        print("\nServer stopped.")
    except Exception as e:
        print(f"Server Error: {e}")

if __name__ == "__main__":
    launch()
