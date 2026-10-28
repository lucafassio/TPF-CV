"""Recompute exploratory summaries from saved predictions and annotations."""
import csv
import json
from pathlib import Path
import numpy as np

root = Path(__file__).resolve().parents[1] / 'docs/baselines'
pred = json.loads((root/'predictions.json').read_text())
ann = json.loads((root/'annotations.json').read_text())
frames = list(csv.DictReader((root/'frames.csv').open()))
summary = {}

def iou(a,b):
    a,b=np.asarray(a),np.asarray(b)
    inter=np.prod(np.maximum(0,np.minimum(a[2:4],b[2:4])-np.maximum(a[:2],b[:2])))
    union=np.prod(a[2:4]-a[:2])+np.prod(b[2:4]-b[:2])-inter
    return float(inter/union) if union else 0

checks=[]
for clip in ['17','18']:
    ps=[p for p in pred if p['clip']==clip]
    fs=[f for f in frames if f['clip']==clip]
    times=np.array([[float(f[x]) for x in ['det_ms','pose_ms','ebard_ms']] for f in fs if f['warmup']=='0'])
    hands=[max(a['box'][2]-a['box'][0],a['box'][3]-a['box'][1]) for a in ann['visible_shooting_hand'] if a['clip']==clip]
    body=np.array([p['scores'][:17] for p in ps])
    # Long bones, score gate at both endpoints; changes include perspective and real motion.
    bone_cv={}
    for name,(a,b) in {'left_upper_arm':(5,7),'right_upper_arm':(6,8),'left_thigh':(11,13),'right_thigh':(12,14)}.items():
        lengths=[np.linalg.norm(np.array(p['keypoints'][a])-p['keypoints'][b]) for p in ps if min(p['scores'][a],p['scores'][b])>=.3]
        bone_cv[name]={'n':len(lengths),'cv':float(np.std(lengths)/np.mean(lengths)) if lengths else None}
    for a in [a for a in ann['ball'] if a['clip']==clip]:
        p=next(p for p in ps if p['frame']==a['frame'])
        candidates=[b for b in p['ebard'] if int(b[5])==0]
        overlaps=[iou(b,a['box']) for b in candidates]
        best=max(overlaps,default=0)
        checks.append({**a,'best_iou':best,'hit_iou03':best>=.3,'hit_iou05':best>=.5,
                       'false_positive_count_iou03':len(candidates)-int(best>=.3)})
    cs=[c for c in checks if c['clip']==clip]
    summary[clip]={
        'n_frames':len(ps), 'person_height_range_px':[min(float(f['bbox_height']) for f in fs),max(float(f['bbox_height']) for f in fs)],
        'visible_hand_max_dimension_px':hands,
        'coverage_mean':{k:float(np.mean([float(f[k]) for f in fs])) for k in ['body_coverage_03','left_hand_coverage_03','right_hand_coverage_03']},
        'body_joint_coverage_03':np.mean(body>=.3,axis=0).tolist(),
        'bone_cv':bone_cv,
        'ms_median':np.median(times,axis=0).tolist(),'ms_p90':np.percentile(times,90,axis=0).tolist(),
        'total_ms_median':float(np.median(times.sum(axis=1))),
        'ball_hits_iou03':sum(c['hit_iou03'] for c in cs),'ball_hits_iou05':sum(c['hit_iou05'] for c in cs),'ball_n':len(cs),
        'contact_hits_iou03':sum(c['hit_iou03'] for c in cs if c['contact']),
        'contact_n':sum(c['contact'] for c in cs),
        'free_hits_iou03':sum(c['hit_iou03'] for c in cs if not c['contact']),
        'free_n':sum(not c['contact'] for c in cs),
        'ball_fp_iou03':sum(c['false_positive_count_iou03'] for c in cs)
    }
(root/'summary.json').write_text(json.dumps(summary,indent=2))
(root/'ball_checks.json').write_text(json.dumps(checks,indent=2))
print(json.dumps(summary,indent=2))
