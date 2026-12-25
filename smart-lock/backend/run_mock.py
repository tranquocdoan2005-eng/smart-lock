import os
import subprocess
import sys

backend_dir = os.path.dirname(os.path.abspath(__file__))
os.environ["DEVICE_MODE"] = "mock"
subprocess.run(
    [
        sys.executable, "-m", "uvicorn",
        "app.main:app",
        "--host", "127.0.0.1",
        "--port", "8000",
    ],
    cwd=backend_dir,
)
