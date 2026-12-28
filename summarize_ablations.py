"""Compare reproduced Haversine ablations with paper Table 5."""

from pathlib import Path
import csv
import sys
import numpy as np


ROOT = Path(__file__).parent
RESULTS = ROOT / "results"
HOURS = (5, 10, 15)
VARIANTS = {
    "without_improvement": {
        "flags": ("False", "False"),
        "paper": {"ct_dma": (5.22, 9.76, 18.56), "ct_new_dma": (4.74, 11.40, 18.97)},
    },
    "only_disloss": {
        "flags": ("True", "False"),
        "paper": {"ct_dma": (4.62, 8.81, 13.14), "ct_new_dma": (4.35, 10.33, 17.20)},
    },
    "only_assloss": {
        "flags": ("False", "True"),
        "paper": {"ct_dma": (4.64, 9.26, 20.64), "ct_new_dma": (4.67, 10.40, 16.74)},
    },
}


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    rows = []
    for dataset in ("ct_dma", "ct_new_dma"):
        for variant, details in VARIANTS.items():
            disloss, assloss = details["flags"]
            result_dir = RESULTS / (
                f"{dataset}_DisLoss_{disloss}_precise_False_bias_False_AssLoss_{assloss}"
            )
            prediction_file = result_dir / (
                "prediction_error_init_18_global_15h_samples_16.npy"
            )
            if not prediction_file.is_file():
                raise FileNotFoundError(f"Missing evaluation output: {prediction_file}")
            predictions = np.load(prediction_file)
            for hour, paper_value in zip(HOURS, details["paper"][dataset]):
                reproduced = float(predictions[hour * 6])
                rows.append({
                    "dataset": dataset,
                    "variant": variant,
                    "hours": hour,
                    "paper_haversine_km": paper_value,
                    "reproduced_haversine_km": reproduced,
                    "absolute_difference_km": abs(reproduced - paper_value),
                })

    with (ROOT / "ablation_comparison.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)

    lines = [
        "# Ablation reproduction results",
        "",
        "Haversine error in km. Values compare the paper with the 16-sample output.",
        "",
        "| Area | Variant | Horizon | Paper | Reproduced | Absolute difference |",
        "| --- | --- | ---: | ---: | ---: | ---: |",
    ]
    for row in rows:
        area = "Area 1" if row["dataset"] == "ct_dma" else "Area 2"
        lines.append(
            f"| {area} | {row['variant']} | {row['hours']} h | "
            f"{row['paper_haversine_km']:.2f} | "
            f"{row['reproduced_haversine_km']:.2f} | "
            f"{row['absolute_difference_km']:.2f} |"
        )
    report = ROOT / "ABLATION_RESULTS.md"
    report.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(report.read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
