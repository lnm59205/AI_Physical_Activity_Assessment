"""Bundle only reproducible project files. Exclude private footage, secrets, history and databases."""
import argparse
from pathlib import Path
import zipfile

ROOT = Path(__file__).resolve().parent

def build(path):
    patterns = [
        "README.md", "requirements*.txt", "run_server.py", "package_delivery.py",
        "test_*.py", "test_studio_live.mjs", "measure_browser.mjs", "tailwind.config.cjs",
        "evaluate_benchmark.py","evaluate_sampling_rate.py","evaluate_research.py","review_technique.py",
        "build_validation_manifest.py", "verify_offline_readiness.py",
        "evaluate_pose_33_vs_75.py", "evaluate_three_branches.py",
        "train_core_form.py", "train_squat_reps.py", "cache_landmarks.py","check_dataset.py",
        "run_chapter4_experiments.py","render_chapter4_figures.py","review_cfrep.*",
        "core_ai/*.py","core_ai/biomechanics_config.json","exercises/*.py",
        "server/gamification.py","server/app.py","server/video_processor.py","server/annotation_api.py",
        "server/database.py","server/auth_token.py","server/processed/.gitkeep","server/uploads/.gitkeep",
        "public/*.html","public/*.js","public/utilities.css","public/core/*.js","public/icons/*.svg",
        "datasets_benchmark/build_ground_truth_manifest.py","datasets_benchmark/validation_manifest.json",
        "datasets_benchmark/public_30_sha256.json","datasets_benchmark/evaluation_manifest.json",
        "docs/data_audit.json","docs/webcam*.json","docs/acceptance/**/*"
    ]
    with zipfile.ZipFile(path,"x",zipfile.ZIP_DEFLATED) as z:
        for p in sorted({p for pat in patterns for p in ROOT.glob(pat) if p.is_file()}):
            if p.name=="test_parity_py_js.py":
                continue
            z.write(p,ROOT.name+"/"+p.relative_to(ROOT).as_posix())
        for name in ["ke_hoach_hoan_thien.md","doi_chieu_squat_cfrep.csv","ban_giao.md"]:
            doc=ROOT.parent/"docs"/name
            if doc.exists():
                z.write(doc,"docs/"+name)
    with zipfile.ZipFile(path) as z:
        assert z.testzip() is None
        print(len(z.namelist()),"files",path)

if __name__=="__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("out",type=Path)
    build(parser.parse_args().out)
