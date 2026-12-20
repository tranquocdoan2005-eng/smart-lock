import os
import subprocess
import sys

os.environ["DEVICE_MODE"] = "mock"
subprocess.run([
    sys.executable, "-m", "uvicorn",
    "backend.app.main:app",
    "--host", "127.0.0.1",
    "--port", "8000",
])