"""
Cong cu terminal trong backend de tao su kien mock (test chi).
KHONG cong khai endpoint debug co the mo khoa ban hardware.
"""
import sys
from app.mock_driver import MockDriver


def main():
    driver = MockDriver()
    driver.connect("mock://")
    print("Mock terminal san sang. Lenh: unlock <pin> | lock | status | event AUTH_FAILED | exit")
    while True:
        try:
            line = input("mock> ").strip()
        except EOFError:
            break
        if not line:
            continue
        parts = line.split()
        cmd = parts[0].lower()
        if cmd == "exit":
            break
        elif cmd == "unlock" and len(parts) >= 2:
            import uuid
            cid = str(uuid.uuid4())
            driver.send_command(cid, "unlock", pin=parts[1])
            print(f"Sent unlock id={cid} pin={parts[1]}")
        elif cmd == "lock":
            import uuid
            cid = str(uuid.uuid4())
            driver.send_command(cid, "lock")
            print(f"Sent lock id={cid}")
        elif cmd == "status":
            import uuid
            cid = str(uuid.uuid4())
            driver.send_command(cid, "status")
            print(f"Sent status id={cid}")
        elif cmd == "event" and len(parts) >= 2:
            evt = driver.simulate_event(parts[1], source="KEYPAD")
            print(f"Event: {evt}")
        else:
            print("Lenh khong biet")
    driver.disconnect()


if __name__ == "__main__":
    main()