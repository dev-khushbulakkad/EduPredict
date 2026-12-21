"""Initial dataset inspection script for the UCI Student Performance (Math) dataset."""

from pathlib import Path
import pandas as pd


RAW_DATA_PATH = Path(__file__).resolve().parents[1] / "data" / "raw" / "student-mat.csv"


def inspect_dataset(data_path: Path = RAW_DATA_PATH) -> pd.DataFrame:
    """Load the raw dataset read-only and print key structural and target summaries."""
    if not data_path.exists():
        raise FileNotFoundError(f"Dataset not found at {data_path}")

    df = pd.read_csv(data_path, sep=";")

    print("=" * 60)
    print("EDUPREDICT — INITIAL DATASET INSPECTION")
    print("=" * 60)
    print(f"Source file: {data_path}")
    print(f"Shape: {df.shape[0]} rows x {df.shape[1]} columns")
    print(f"Duplicate rows: {int(df.duplicated().sum())}")
    print(f"Total missing values: {int(df.isna().sum().sum())}")

    print("\n--- Column Data Types ---")
    for col, dtype in df.dtypes.items():
        missing = int(df[col].isna().sum())
        print(f"  {col:<12} {str(dtype):<10} missing={missing}  unique={df[col].nunique()}")

    print("\n--- Target Variable (G3) Distribution ---")
    g3 = df["G3"]
    print(g3.describe().to_string())
    print(f"G3 == 0 count: {int((g3 == 0).sum())} ({(g3 == 0).mean() * 100:.2f}%)")
    print(f"G3 range: [{int(g3.min())}, {int(g3.max())}]")

    print("\n--- First 3 Rows (sample) ---")
    print(df.head(3).to_string())
    return df


if __name__ == "__main__":
    inspect_dataset()
