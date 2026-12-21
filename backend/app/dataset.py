import csv
from pathlib import Path
from typing import Dict,List

from app.schemas import Landmark

GESTURE_LABELS = ["open_palm", "thumbs_up", "two_fingers", "pinch", "none"]

CSV_PATH = Path(__file__).resolve().parents[1] / "data" / "gestures.csv"

HEADER = ["label", "take_id"] + [
    f"{axis}{i}" for i in range(21) for axis in ("x", "y", "z")
]

def append_sample(label: str, take_id: str, landmarks: List[Landmark]) -> None:
    file_exists = CSV_PATH.exists()
    row = [label, take_id]
    for point in landmarks:
        row.extend([point.x, point.y, point.z])

    with open(CSV_PATH, "a", newline="") as f:
        writer = csv.writer(f)
        if not file_exists:
            writer.writerow(HEADER)
        writer.writerow(row)

        
def get_counts() -> Dict[str, int]:
    counts = {label: 0 for label in GESTURE_LABELS}
    if not CSV_PATH.exists():
        return counts

    with open(CSV_PATH, newline="") as f:
        for row in csv.DictReader(f):
            if row["label"] in counts:
                counts[row["label"]] += 1
    return counts