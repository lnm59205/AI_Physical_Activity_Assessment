"""Re-match the fixed baseline CSV and prepare local, time-bounded video review."""
import csv
import json
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent
DATA = ROOT / 'datasets_benchmark'


def baseline():
    from core_ai.event_scoring import event_scores
    from run_chapter4_experiments import metrics
    source = ROOT.parent / 'docs' / 'doi_chieu_squat_cfrep.csv'
    pred = defaultdict(list)
    with source.open(encoding='utf-8-sig') as f:
        rows = list(csv.DictReader(f))
    for row in rows:
        if row['ket_thuc_du_doan_s']:
            pred[row['video_id']].append(dict(time_sec=float(row['ket_thuc_du_doan_s']),
                                               verdict=row['ket_luan_he_thong']))
    group = [(v,sorted(pred[v['video_id']],key=lambda p:p['time_sec']))
             for v in json.loads((DATA/'evaluation_manifest.json').read_text(encoding='utf8'))['videos']
             if v['source']=='CFRep']
    result, matrix = metrics(group)
    assert (result['tp'],result['fn'],result['fp'],round(result['f1'],3)) == (156,28,3,.910)
    return dict(overall=result,matrix=matrix,views={view:metrics([(v,p) for v,p in group if v['view_angle']==view])[0]
                for view in ('frontal_0','45_oblique','90_side')}),rows


def generate(snapshot, out):
    # Run the preserved implementation, with its own projection and filter code.
    sys.path.insert(0,str(snapshot))
    from run_chapter4_experiments import load_cached_video,run_cached_sequence,BiomechanicsEngine
    from datasets_benchmark.build_ground_truth_manifest import compute_sha256
    original = BiomechanicsEngine.evaluate_landmarks
    details = {}
    def capture(self,*args,**kwargs):
        tel = original(self,*args,**kwargs)
        if tel.get("rep_just_completed") and tel.get("last_rep_detail"):
            rep = tel["last_rep_detail"]
            details[round(rep["time_stamp"],2)] = rep
        return tel
    BiomechanicsEngine.evaluate_landmarks = capture
    with (ROOT.parent/'docs/doi_chieu_squat_cfrep.csv').open(encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    videos = json.loads((DATA/'evaluation_manifest.json').read_text(encoding="utf8"))["videos"]
    summary = []
    for v in videos:
        if v["source"]!="CFRep":
            continue
        vid = v["video_id"]
        cache = snapshot / 'datasets_benchmark' / 'landmark_cache' / (vid+'.npz')
        data = load_cached_video(cache)
        details.clear()
        start = time.perf_counter()
        res = run_cached_sequence(data,'squat')
        summary.append(dict(video=vid, sha256=v["sha256"], cache_sha256=compute_sha256(cache),
                            seconds=round(time.perf_counter()-start,3),
                            counts=dict(Counter(p["verdict"] for p in res["pred_reps"])),predictions=res["pred_reps"]))
        times = data["timestamps"]
        points = data["norm_landmarks"][:,[11,12,23,24,25,26,27,28]][:,:,[0,1,3]]
        for row in rows:
            if row["video_id"]!=vid:
                continue
            t = float(row["ket_thuc_du_doan_s"] or row["ket_thuc_nguon_s"])
            rep = details.get(t,{})
            if row["ket_thuc_du_doan_s"]:
                assert rep and rep['error_code']==row["ma_he_thong"],(vid,t)
            tech = rep.get("technique",{})
            gt = v['reps'][int(row['rep_nguon'])-1] if row['rep_nguon'] else {}
            a,b = gt.get('t_start',max(0,t-1.5)),gt.get('t_end',t)
            window = np.where((times>=a)&(times<=b))[0]
            angles = np.asarray(res["angles"])[window]
            visible = window[angles>0]
            bottom = tech.get("bottom_sec")
            if bottom is None and len(visible):
                bottom = float(times[visible[np.argmin(np.asarray(res["angles"])[visible])]])
            frame = int(np.argmin(abs(times-bottom))) if bottom is not None else None
            vis = points[frame,:,2] if frame is not None else []
            row.update(start=a,end=b,bottom=bottom,method=tech.get("depth_method"),
                       visibility=[round(float(s),2) for s in vis],gap=tech.get('depth_gap_reason'),
                       depth=tech.get("depth_supported_ratio"),torso=rep.get("max_torso_angle"),
                       review="Chưa phân xử",file=str((DATA/v["file"]).resolve().as_uri()),
                       fps=data["fps"],offset=int(window[0]),
                       points=np.round(points[window].astype(float),3).tolist())
    out.mkdir(parents=True,exist_ok=True)
    (out/'before.json').write_text(json.dumps(summary,indent=2),encoding='utf8')
    with (out/'review.csv').open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=[k for k in rows[0] if k not in ('points','file')],extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)
    html=(ROOT/'review_cfrep.html').read_text(encoding="utf8")
    (out/'review.html').write_text(html.replace('/*DATA*/[]',json.dumps(rows)),encoding="utf8")


if __name__=='__main__':
    if len(sys.argv)==3:
        generate(Path(sys.argv[1]),Path(sys.argv[2]))
    else:
        print(json.dumps(baseline()[0],indent=2))
