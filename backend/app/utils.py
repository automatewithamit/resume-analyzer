import os, time

REPORT_DIR = "backend/reports"


def save_report(text: str) -> str:
    os.makedirs(REPORT_DIR, exist_ok=True)
    name = f"report_{int(time.time())}.txt"
    path = os.path.join(REPORT_DIR, name)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    return path
