# Face Recognition Door Lock - Accuracy Evaluation Report

## Summary Metrics Table

| Metric | Count / Percentage | Definition / Formula |
| :--- | :--- | :--- |
| **Total Trials** | 2 | Total test attempts logged |
| **True Positives (TP)** | 1 | Known face correctly recognized |
| **True Negatives (TN)** | 0 | Unknown face correctly rejected |
| **False Negatives (FN)** | 0 | Known face incorrectly rejected (FRR component) |
| **False Positives (FP)** | 1 | Unknown face or wrong person accepted (FAR component) |
| **Overall Accuracy** | **50.00%** | $(TP + TN) / 	ext{Total}$ |
| **False Acceptance Rate (FAR)** | **100.00%** | $FP / (FP + TN)$ |
| **False Rejection Rate (FRR)** | **0.00%** | $FN / (TP + FN)$ |

Generated automatically from `accuracy_log.csv`.
