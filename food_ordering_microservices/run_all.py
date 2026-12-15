import subprocess, sys, time, signal
from pathlib import Path

ROOT = Path(__file__).resolve().parent
commands = [
    ("User Service", ROOT/"services"/"user_service"/"app.py"),
    ("Restaurant/Menu Service", ROOT/"services"/"catalog_service"/"app.py"),
    ("Cart Service", ROOT/"services"/"cart_service"/"app.py"),
    ("Order Service", ROOT/"services"/"order_service"/"app.py"),
    ("Payment Service", ROOT/"services"/"payment_service"/"app.py"),
    ("Delivery/Tracking Service", ROOT/"services"/"delivery_service"/"app.py"),
    ("API Gateway", ROOT/"gateway"/"app.py"),
]
processes = []
try:
    for name, script in commands:
        print(f"Starting {name}...")
        processes.append(subprocess.Popen([sys.executable, str(script)], cwd=ROOT))
        time.sleep(0.7)
    print("\\nAll services started. Open http://127.0.0.1:5000")
    print("Press Ctrl+C to stop all services.")
    while True:
        for (name, _), process in zip(commands, processes):
            if process.poll() is not None:
                raise RuntimeError(f"{name} stopped unexpectedly (exit code {process.returncode}).")
        time.sleep(1)
except KeyboardInterrupt:
    print("\\nStopping services...")
except Exception as exc:
    print(f"\\nERROR: {exc}")
finally:
    for process in processes:
        if process.poll() is None:
            process.terminate()
    for process in processes:
        try: process.wait(timeout=3)
        except subprocess.TimeoutExpired: process.kill()
