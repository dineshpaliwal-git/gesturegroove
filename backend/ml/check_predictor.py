import pandas as pd

from app import predictor
from app.dataset import CSV_PATH
from app.schemas import Landmark


def row_to_landmarks(row):
    return [
        Landmark(x=row[f"x{i}"], y=row[f"y{i}"], z=row[f"z{i}"])
        for i in range(21)
    ]


def main():
    if not predictor.load_model():
        print("Model file not found. Run: python -m ml.train")
        return

    df = pd.read_csv(CSV_PATH)
    for label, group in df.groupby("label"):
        sample = group.sample(30, random_state=1)
        correct = 0
        for _, row in sample.iterrows():
            gesture, confidence, _ = predictor.predict(row_to_landmarks(row))
            if gesture == label:
                correct += 1
        print(f"{label}: {correct}/30 correct")


if __name__ == "__main__":
    main()