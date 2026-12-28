# MART 論文重現

對應論文為 *MART: Ship Trajectory Prediction Model Based on Multi-Dimensional Attribute Association of Trajectory Points*，程式來源為作者的 GitHub 倉庫。

## 執行

在 PowerShell 中執行 setup_reproduction.ps1 建立 Python 3.11/CUDA 環境，再執行 run_reproduction.ps1。腳本會先合併 Area 2 的 6 份訓練資料，然後對尚未完成的區域訓練 MART 並評估 15 小時軌跡，使用 16 次取樣。權重、逐 epoch 圖片、Haversine 誤差和日誌會存到 results/；已存在完整評估檔的區域會自動略過。

要即時看訓練／評估進度，在另一個 PowerShell 視窗執行 `.\monitor_reproduction.ps1`。監測器每 5 秒刷新一次；可用 `.\monitor_reproduction.ps1 -RefreshSeconds 2` 調整間隔，或加 `-Once` 只讀取一次狀態。按 Ctrl+C 結束監測，不會停止實驗。

run_ablations.ps1 會再跑 3 種 ablation（關閉兩項 loss、只開 DisLoss、只開 AssLoss），每種都跑兩個區域。這些是額外 6 次訓練。

## 論文表格目標值

表 2：5 h / 10 h / 15 h Haversine 誤差（km）。

| 模型 | Area 1 | Area 2 |
| --- | --- | --- |
| seq2seq | 4.43 / 9.24 / 15.58 | 4.83 / 11.49 / 19.64 |
| seq2seq_attn | 4.46 / 8.93 / 15.68 | 4.64 / 10.72 / 18.99 |
| TrAISformer | 5.22 / 9.76 / 18.56 | 4.74 / 11.40 / 18.97 |
| MART | 4.30 / 8.07 / 14.10 | 4.19 / 9.57 / 16.04 |

表 2：5 h / 10 h / 15 h Fréchet 誤差（km）。

| 模型 | Area 1 | Area 2 |
| --- | --- | --- |
| seq2seq | 5.31 / 11.48 / 22.10 | 5.50 / 13.13 / 22.51 |
| seq2seq_attn | 5.22 / 10.41 / 20.27 | 5.43 / 12.47 / 21.66 |
| TrAISformer | 6.13 / 12.88 / 30.17 | 5.31 / 12.97 / 21.76 |
| MART | 5.06 / 9.74 / 18.99 | 4.97 / 11.24 / 18.82 |

表 5：ablation 的 5 h / 10 h / 15 h Haversine 誤差（km）。

| 變體 | Area 1 | Area 2 |
| --- | --- | --- |
| 不使用改良 loss | 5.22 / 9.76 / 18.56 | 4.74 / 11.40 / 18.97 |
| 只用 DisLoss | 4.62 / 8.81 / 13.14 | 4.35 / 10.33 / 17.20 |
| 只用 AssLoss | 4.64 / 9.26 / 20.64 | 4.67 / 10.40 / 16.74 |
| MART | 4.30 / 8.07 / 14.10 | 4.19 / 9.57 / 16.04 |

表 5：ablation 的 5 h / 10 h / 15 h Fréchet 誤差（km）。

| 變體 | Area 1 | Area 2 |
| --- | --- | --- |
| 不使用改良 loss | 6.13 / 12.88 / 30.17 | 5.31 / 12.97 / 21.76 |
| 只用 DisLoss | 5.27 / 9.41 / 20.51 | 5.33 / 12.90 / 22.42 |
| 只用 AssLoss | 5.62 / 13.11 / 21.55 | 5.04 / 11.77 / 19.43 |
| MART | 5.06 / 9.74 / 18.99 | 4.97 / 11.24 / 18.82 |

## 可重現範圍

作者倉庫提供 MART、資料和 Haversine 評估，但沒有 seq2seq、seq2seq_attn 或 TrAISformer 的基線實作，也沒有 Fréchet 評估程式。這份工作因此能重現 MART 與 ablation 的 Haversine 結果，無法只靠作者倉庫重建表 2/5 的 Fréchet 欄位或基線結果。

論文寫 Area 2 共 78,647 條軌跡；倉庫提供的 6 個訓練 shard、validation 和 test 合計 78,642 條，差 5 條。重現會按倉庫原始資料執行並記錄此差異。

## 空間與執行時間

目前在 RTX 4060 8 GB 環境中，程式、Python 環境、資料與已產生結果共占約 4.9 GB；建議主實驗至少預留 10 GB 可用空間。若接著執行三種消融變體（共六個區域/變體組合），建議預留 15 GB。

Area 1 的完整訓練與評估實測約 2 小時 24 分。Area 2 每個訓練 epoch 約 13 分鐘，測試集也較大；兩區域的 MART 主實驗估計約 14–17 小時。三種消融變體的額外六組訓練與評估，估計再需約兩天；實際時間會依早停輪數和硬體負載變動。

## 網頁監測

在 PowerShell 執行 `\.start_monitor_web.ps1`，會啟動本機網頁服務並開啟 `http://127.0.0.1:8765/`。頁面每 5 秒更新整體估算百分比、各區域訓練／評估進度、GPU 使用狀況，以及評估完成後的 Haversine 對照。服務只監聽本機；執行 `\.stop_monitor_web.ps1` 可停止。
