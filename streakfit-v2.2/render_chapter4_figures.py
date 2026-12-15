"""
Vẽ tự động các biểu đồ Chương 4 từ docs/CHAPTER4_RESULTS.json:
- Hình 4.1: Ma trận nhầm lẫn (Confusion Matrix) của Squat & Push-up.
- Hình 4.2: Đồ thị chồng đường cong góc khớp (Raw vs EMA vs 1€ Filter + vạch pha FSM).
"""
import argparse
import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DOCS_DIR = os.path.join(BASE_DIR, "docs")


def render_confusion_matrices(results: dict, out_dir: str):
    cms = results.get("confusion_matrices", {})
    labels = ["VALID", "FAULT", "UNASSESSABLE"]
    short_labels = ["Đạt", "Lỗi", "Không chấm"]

    n = max(1,len(cms))
    fig, axes = plt.subplots((n+1)//2, 2, figsize=(10.2,4.4*((n+1)//2)), layout="constrained", facecolor="#ffffff")
    for ax, ex in zip(axes.flat,list(cms)+["N/A","N/A"]):
        title = ex
        mat = np.zeros((3, 3), dtype=int)
        ex_cm = cms.get(ex, {})
        for i, gt in enumerate(labels):
            row = ex_cm.get(gt, {})
            for j, pred in enumerate(labels):
                mat[i, j] = int(row.get(pred, 0))

        if not mat.sum():
            ax.set_axis_off()
            ax.text(.5,.5,title + " · N/A",ha="center")
            continue
        im = ax.imshow(mat, cmap="Blues", aspect="auto")
        ax.set_xticks(range(3), short_labels)
        ax.set_yticks(range(3), short_labels)
        ax.set_xlabel("Nhãn dự đoán (Predicted)")
        ax.set_ylabel("Nhãn thực tế (Ground Truth)")
        ax.set_title(f"Ma trận nhầm lẫn — {title}")

        thresh = mat.max() / 2.0 if mat.max() > 0 else 1.0
        for i in range(3):
            for j in range(3):
                color = "#ffffff" if mat[i, j] > thresh else "#1e293b"
                ax.text(j, i, str(mat[i, j]), ha="center", va="center", color=color, fontsize=11, fontweight="bold")
        fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04)

    for ext in ("png", "pdf"):
        fig.savefig(os.path.join(out_dir, f"FIG_4_1_CONFUSION_MATRIX.{ext}"), dpi=180)
    plt.close(fig)


def render_filter_fsm_trace(results: dict, out_dir: str):
    trace = results.get("sample_trace")
    if not trace or not trace.get("timestamps"):
        return

    ts = np.asarray(trace["timestamps"], dtype=float)
    raw = np.asarray(trace["raw"], dtype=float)
    ema = np.asarray(trace["ema"], dtype=float)
    oe = np.asarray(trace["one_euro"], dtype=float)
    states = trace.get("fsm_states", [])

    fig, ax = plt.subplots(figsize=(10.0, 4.5), layout="constrained", facecolor="#ffffff")
    ax.plot(ts, raw, color="#94a3b8", lw=1.2, alpha=0.85, label="Tín hiệu thô (Raw)")
    ax.plot(ts, ema, color="#d97706", lw=1.6, ls="--", label="Lọc EMA tĩnh")
    ax.plot(ts, oe, color="#2563eb", lw=2.0, label="1€ Filter (Đề xuất)")

    # Highlight FSM phase transitions
    prev_st = None
    labeled_phases = set()
    phase_colors = {"DOWN": "#f59e0b", "BOTTOM": "#10b981", "UP": "#6366f1"}
    for t_val, st in zip(ts, states):
        if st != prev_st and st in phase_colors:
            lbl = f"Pha {st}" if st not in labeled_phases else None
            labeled_phases.add(st)
            ax.axvline(t_val, color=phase_colors[st], ls=":", lw=1.2, alpha=0.75, label=lbl)
        prev_st = st

    ax.set_xlabel("Thời gian (giây)")
    ax.set_ylabel("Góc khớp chính (°)")
    ax.set_title(f"Đối chứng bộ lọc & Chuyển pha FSM ({trace.get('exercise', '')} — {trace.get('video_id', '')})")
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", color="#e2e8f0", lw=0.7)
    ax.legend(frameon=False, ncol=3, fontsize=8.5, loc="lower left")

    for ext in ("png", "pdf"):
        fig.savefig(os.path.join(out_dir, f"FIG_4_2_FILTER_FSM_TRACE.{ext}"), dpi=180)
    plt.close(fig)


def render_all(results_json_path: str, out_dir: str = DOCS_DIR):
    with open(results_json_path, "r", encoding="utf-8") as f:
        results = json.load(f)
    os.makedirs(out_dir, exist_ok=True)
    render_confusion_matrices(results, out_dir)
    render_filter_fsm_trace(results, out_dir)


def main():
    parser = argparse.ArgumentParser(description="Render Chapter 4 figures (Fig 4.1 & 4.2)")
    parser.add_argument("--results", default=os.path.join(DOCS_DIR, "CHAPTER4_RESULTS.json"))
    parser.add_argument("--out-dir", default=DOCS_DIR)
    args = parser.parse_args()
    render_all(args.results, args.out_dir)
    print(f"Rendered Fig 4.1 and Fig 4.2 into {args.out_dir}")


if __name__ == "__main__":
    main()
