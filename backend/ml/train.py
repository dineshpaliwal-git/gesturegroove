import joblib
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
)
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC

from app.dataset import CSV_PATH
from ml.features import normalize_landmarks

MODEL_PATH = CSV_PATH.parents[1] / "models" / "gesture_model.joblib"


def load_data():
    df = pd.read_csv(CSV_PATH)
    coord_columns = [c for c in df.columns if c not in ("label", "take_id")]
    X = normalize_landmarks(df[coord_columns].to_numpy())
    return df, X


def split_by_take(df):
    takes_per_label = df.groupby("label")["take_id"].nunique()
    if (takes_per_label < 2).any():
        raise ValueError("Each label needs at least 2 takes:\n" + str(takes_per_label))

    test_takes = df.groupby("label")["take_id"].max()
    is_test = df["take_id"].isin(test_takes.values).to_numpy()
    return ~is_test, is_test


def build_models():
    return {
        "Random Forest": RandomForestClassifier(
            n_estimators=200, class_weight="balanced", random_state=42
        ),
        "SVM": make_pipeline(
            StandardScaler(),
            SVC(kernel="rbf", probability=True, class_weight="balanced", random_state=42),
        ),
        "MLP": make_pipeline(
            StandardScaler(),
            MLPClassifier(hidden_layer_sizes=(64, 32), max_iter=500, random_state=42),
        ),
    }


def main():
    df, X = load_data()
    y = df["label"].to_numpy()

    train_mask, test_mask = split_by_take(df)
    X_train, y_train = X[train_mask], y[train_mask]
    X_test, y_test = X[test_mask], y[test_mask]

    print("Rows:", len(df), "| train:", len(X_train), "| test:", len(X_test))
    print("Takes per label:")
    print(df.groupby("label")["take_id"].nunique())
    print()

    labels = sorted(set(y))
    results = {}
    for name, model in build_models().items():
        model.fit(X_train, y_train)
        predictions = model.predict(X_test)
        accuracy = accuracy_score(y_test, predictions)
        macro_f1 = f1_score(y_test, predictions, average="macro")
        results[name] = (macro_f1, predictions)
        print(f"{name}: accuracy={accuracy:.3f}  macro_f1={macro_f1:.3f}")

    best_name = max(results, key=lambda name: results[name][0])
    best_predictions = results[best_name][1]
    print()
    print("Best model:", best_name)
    print(classification_report(y_test, best_predictions))

    cm = confusion_matrix(y_test, best_predictions, labels=labels)
    print("Confusion matrix (rows = true label, columns = predicted):")
    print(pd.DataFrame(cm, index=labels, columns=labels))

    final_model = build_models()[best_name]
    final_model.fit(X, y)
    MODEL_PATH.parent.mkdir(exist_ok=True)
    joblib.dump({"model": final_model, "labels": list(final_model.classes_)}, MODEL_PATH)
    print()
    print("Saved model to", MODEL_PATH)


if __name__ == "__main__":
    main()