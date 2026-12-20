import os
import subprocess
import sys

os.environ["DEVICE_MODE"] = "hardware"
print("CHU Y: Chon COM qua Desktop admin truoc khi chay hardware.")
print("Khoi dong backend voi hardware mode...")
subprocess.run([
    sys.executable, "-m", "uvicorn",
    "backend.app.main:app",
    "--host", "0.0.0.0",
    "--port", "8000",
])