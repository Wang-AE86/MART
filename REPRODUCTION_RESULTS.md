# Reproduction results

Haversine error in km. Reproduced values use the 16-sample output from the authors' MART implementation.

| Area | Horizon | Paper | Reproduced | Absolute difference |
| --- | ---: | ---: | ---: | ---: |
| Area 1 | 5 h | 4.30 | 4.25 | 0.05 |
| Area 1 | 10 h | 8.07 | 8.15 | 0.08 |
| Area 1 | 15 h | 14.10 | 13.81 | 0.29 |
| Area 2 | 5 h | 4.19 | 4.20 | 0.01 |
| Area 2 | 10 h | 9.57 | 9.91 | 0.34 |
| Area 2 | 15 h | 16.04 | 16.63 | 0.59 |

The paper's baseline and ablation comparisons are not reproduced by the published GitHub repository: it contains no baseline code and does not implement Fréchet evaluation.
