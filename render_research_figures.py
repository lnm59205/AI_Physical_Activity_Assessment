"""Render the benchmark summary and an example failure from saved results."""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator


def main():
    docs = Path("docs")
    corpus = json.loads((docs / "RESEARCH_RESULTS.json").read_text(encoding="utf-8"))
    rates = json.loads((docs / "SAMPLING_RATE_RESULTS.json").read_text(encoding="utf-8"))
    fig = plt.figure(figsize=(10.6, 7.4), layout="constrained", facecolor="#ffffff")
    grid = fig.add_gridspec(2, 2, height_ratios=(1, 1.3))
    sampling = fig.add_subplot(grid[0, 0])
    fusion = fig.add_subplot(grid[0, 1])
    trace = fig.add_subplot(grid[1, :])
    colors = {"frames": "#cf7e57", "elapsed": "#265e91"}

    for j, mode in enumerate(("frames", "elapsed")):
        rows = [r for r in rates if r["mode"] == mode]
        bars = sampling.bar([i + (j - 0.5) * 0.36 for i in range(len(rows))], [r["fn"] for r in rows],
                            width=0.34, color=colors[mode], label=("Đếm khung hình" if j == 0 else "Tính theo thời gian"))
        sampling.bar_label(bars, padding=2, fontsize=9)
    sampling.set(xticks=[0, 1, 2], xticklabels=["24", "30", "60"], xlabel="FPS mô phỏng",
                 ylabel="Số lỗi bị bỏ sót", ylim=(0, 20), title="A. Phát hiện võng lưng trên mô phỏng")
    sampling.legend(frameon=False, fontsize=9)
    sampling.yaxis.set_major_locator(MaxNLocator(nbins=5, integer=True))

    configurations = ["legacy", "softmax", "guarded"]
    rows = [next(r for r in corpus["aggregate"] if r["source"] == "CFRep" and r["view"] == "side"
                 and r["variant"] == name) for name in configurations]
    bars = fusion.bar(["Cách cũ", "Softmax", "Softmax + Guard"], [r["mae"] for r in rows],
                      color=["#a9b6c4", "#71a9b5", "#265e91"], width=0.58)
    fusion.bar_label(bars, labels=[f"{r['mae']:.3f}" for r in rows], padding=3, fontsize=9)
    fusion.set(ylim=(0, max(0.4, max(r["mae"] for r in rows) * 1.4)),
               ylabel="MAE (lần lặp/clip)", title=f"B. Đếm squat ngang trên CFRep ({rows[0]['clips']} clip)")
    fusion.tick_params(axis="x", labelsize=9)

    clip = next(c for c in corpus["clips"] if c["id"] == "qevd_0013_squat")
    trace.plot([p["time_sec"] for p in clip["trace"]],
               [p["angles"]["guarded"] for p in clip["trace"]], color="#265e91", lw=1.7, label="Góc gối chiếu 2D")
    trace.axhline(138, lw=1.05, color="#cf7e57", ls="--", label="Ngưỡng vào pha hạ (138°)")
    for i, event in enumerate(clip["reference_events"]):
        trace.axvline(event["time_sec"], color="#697484", alpha=0.62, lw=1.05, ls=":",
                      label="Mốc kết thúc gán từ video" if i == 0 else None)
    for i, event in enumerate(clip["results"]["guarded"]["events"]):
        trace.axvline(event["time_sec"], color="#517c46", lw=1.15, label="Hệ thống đếm" if i == 0 else None)
    trace.set(xlabel="Thời điểm trong video gốc (giây)", ylabel="Góc gối (°)",
              title="C. Squat chính diện ở clip QEVD 0013")
    trace.legend(frameon=False, loc="center", bbox_to_anchor=(0.5, 0.46), ncol=3, fontsize=9)

    for ax in (sampling, fusion, trace):
        ax.spines[["top", "right"]].set_visible(False)
        ax.grid(axis="y", color="#dfe5ed", lw=0.65)
        ax.set_axisbelow(True)
    fig.savefig(docs / "RESEARCH_FIGURE.png", dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    main()
