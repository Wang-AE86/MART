"""Compare the reproduced MART Haversine checkpoints with paper Table 2."""

from pathlib import Path
import csv
import sys
import numpy as np


ROOT = Path(__file__).parent
RESULTS = ROOT / "results"
STEPS = (5, 10, 15)
PAPER = {
    "ct_dma": (4.30, 8.07, 14.10),
    "ct_new_dma": (4.19, 9.57, 16.04),
}
SUMMARY = ROOT / "reproduction_comparison.csv"
REPORT = ROOT / "REPRODUCTION_RESULTS.md"


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    rows = []
    for dataset, expected in PAPER.items():
        result_dir = RESULTS / (
            f"{dataset}_DisLoss_True_precise_False_bias_False_AssLoss_True"
        )
        prediction_file = result_dir / (
            "prediction_error_init_18_global_15h_samples_16.npy"
        )
        if not prediction_file.is_file():
            raise FileNotFoundError(f"Missing evaluation output: {prediction_file}")
        predictions = np.load(prediction_file)
        values = tuple(float(predictions[hour * 6]) for hour in STEPS)
        for hour, paper_value, reproduced in zip(STEPS, expected, values):
            rows.append({
                "dataset": dataset,
                "hours": hour,
                "paper_haversine_km": paper_value,
                "reproduced_haversine_km": reproduced,
                "absolute_difference_km": abs(reproduced - paper_value),
            })

    with SUMMARY.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)

    lines = [
        "# Reproduction results",
        "",
        "Haversine error in km. Reproduced values use the 16-sample output from "
        "the authors' MART implementation.",
        "",
        "| Area | Horizon | Paper | Reproduced | Absolute difference |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    for row in rows:
        area = "Area 1" if row["dataset"] == "ct_dma" else "Area 2"
        lines.append(
            f"| {area} | {row['hours']} h | {row['paper_haversine_km']:.2f} | "
            f"{row['reproduced_haversine_km']:.2f} | "
            f"{row['absolute_difference_km']:.2f} |"
        )
    lines.extend([
        "",
        "The paper's baseline and ablation comparisons are not reproduced by "
        "the published GitHub repository: it contains no baseline code and "
        "does not implement Fréchet evaluation.",
    ])
    REPORT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(REPORT.read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
