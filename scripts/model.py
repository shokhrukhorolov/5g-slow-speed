import warnings

import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, precision_score, recall_score
from sklearn.model_selection import GroupKFold, cross_val_predict
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
warnings.filterwarnings("ignore", message=".*encountered in matmul")

HORIZON = 10
SLOW = 5
THRESHOLD = 0.5
RADIO = ["rsrp", "rsrq", "snr", "cqi", "phone_speed_kmh", "is_5g"]
HISTORY = ["dl_mbit", "mean_last_5", "std_last_5"]


def load(path="data/downloads_clean.csv"):
    df = pd.read_csv(path, parse_dates=["ts"]).sort_values(["trace", "ts"])
    g = df.groupby("trace")
    df["mean_last_5"] = g["dl_mbit"].transform(lambda s: s.rolling(5, min_periods=1).mean())
    df["std_last_5"] = g["dl_mbit"].transform(lambda s: s.rolling(5, min_periods=2).std())
    df["next_mean"] = sum(g["dl_mbit"].shift(-i) for i in range(1, HORIZON + 1)) / HORIZON
    gap = (g["ts"].shift(-HORIZON) - df["ts"]).dt.total_seconds()
    df = df[df["next_mean"].notna() & (gap <= HORIZON + 2)].reset_index(drop=True)
    df["slow"] = (df["next_mean"] < SLOW).astype(int)
    return df


def main():
    df = load()
    y = df["slow"]
    print(f"{len(df)} seconds, {df['trace'].nunique()} traces, {y.mean():.1%} slow\n")

    logreg = make_pipeline(SimpleImputer(), StandardScaler(), LogisticRegression(max_iter=1000))
    forest = make_pipeline(
        SimpleImputer(),
        RandomForestClassifier(n_estimators=200, min_samples_leaf=50, random_state=0, n_jobs=-1),
    )
    # keep each recording in one piece, otherwise the model just cheats
    cv = GroupKFold(n_splits=5)

    def report(name, score, pred):
        print(f"{name:34s} AP {average_precision_score(y, score):.2f}  "
              f"precision {precision_score(y, pred):.2f}  recall {recall_score(y, pred):.2f}")

    report("Baseline: slow now = slow next", -df["mean_last_5"], df["mean_last_5"] < SLOW)
    for name, model, cols in [
        ("Random forest, radio only", forest, RADIO),
        ("Logistic regression, all", logreg, RADIO + HISTORY),
        ("Random forest, all", forest, RADIO + HISTORY),
    ]:
        p = cross_val_predict(model, df[cols], y, groups=df["trace"], cv=cv, method="predict_proba")[:, 1]
        report(name, p, p >= THRESHOLD)


if __name__ == "__main__":
    main()