"""Small CPU baseline. Assets and videos stay outside Git; see report for protocol."""
import argparse
import csv
import hashlib
import json
import os
import platform
import time
from pathlib import Path

import cv2
import numpy as np
import onnxruntime as ort
import torch
from rtmlib import RTMPose, YOLOX, draw_skeleton
from ultralytics import YOLO


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--assets', type=Path, required=True)
    ap.add_argument('--out', type=Path, required=True)
    ap.add_argument('--clips', nargs='+', default=['17', '18'])
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    assets = args.assets
    torch.set_num_threads(4)
    cv2.setNumThreads(4)
    # Fix ONNX CPU thread count for reproducible timing on laptops.
    original_session = ort.InferenceSession
    def session(*a, **kw):
        opts = ort.SessionOptions()
        opts.intra_op_num_threads = 4
        opts.inter_op_num_threads = 1
        kw['sess_options'] = opts
        return original_session(*a, **kw)
    ort.InferenceSession = session
    det = YOLOX(str(assets / 'yolox/end2end.onnx'), model_input_size=(640, 640), backend='onnxruntime', device='cpu')
    pose = RTMPose(str(assets / 'rtmw/end2end.onnx'), model_input_size=(192, 256), backend='onnxruntime', device='cpu')
    ball = YOLO(str(assets / 'ebard.pt'))
    print('Classes:', ball.names, flush=True)
    # Manual seed identifies the shooter, not an oracle bounding box.
    # Video 20 is excluded: the closeup cuts at release.
    clips = [('17', 252, 396, (900, 435)), ('18', 216, 336, (680, 415))]
    meta = {'python': platform.python_version(), 'processor': platform.processor(),
            'torch': torch.__version__, 'opencv': cv2.__version__, 'onnxruntime': ort.__version__,
            'threads': 4, 'device': 'cpu', 'stride': 4, 'confidence': 0.25,
            'ball_classes': ball.names, 'model_sha256': {}}
    for p in [assets/'ebard.pt', assets/'rtmw/end2end.onnx', assets/'yolox/end2end.onnx']:
        meta['model_sha256'][p.relative_to(assets).as_posix()] = hashlib.sha256(p.read_bytes()).hexdigest()
    rows, predictions = [], []
    for clip, start, end, anchor in clips:
        if clip not in args.clips:
            continue
        path = assets / f'bkn-vs-det-0022400861_{clip}.mp4'
        cap = cv2.VideoCapture(str(path))
        fps = cap.get(cv2.CAP_PROP_FPS)
        meta[clip] = {'fps': fps, 'frames': int(cap.get(cv2.CAP_PROP_FRAME_COUNT)),
                      'width': int(cap.get(3)), 'height': int(cap.get(4)),
                      'start': start, 'end_exclusive': end, 'seed_xy': anchor,
                      'sha256': hashlib.sha256(path.read_bytes()).hexdigest()}
        writer = cv2.VideoWriter(str(args.out/f'overlay_{clip}.mp4'), cv2.VideoWriter_fourcc(*'mp4v'), fps/4, (1280, 720))
        previous = np.array(anchor, dtype=float)
        for j, fi in enumerate(range(start, end, 4)):
            cap.set(cv2.CAP_PROP_POS_FRAMES, fi)
            ok, im = cap.read()
            if not ok:
                raise RuntimeError(f'Cannot decode {clip}:{fi}')
            t = time.perf_counter()
            boxes = np.asarray(det(im))
            dt = (time.perf_counter()-t)*1000
            if len(boxes) == 0:
                raise RuntimeError(f'No people {clip}:{fi}')
            centers = (boxes[:,:2]+boxes[:,2:4])/2
            ix = int(np.argmin(np.linalg.norm(centers-previous,axis=1)))
            bbox = boxes[ix,:4]
            previous = centers[ix]
            t = time.perf_counter()
            k, s = pose(im, bboxes=[bbox])
            pt = (time.perf_counter()-t)*1000
            t = time.perf_counter()
            result = ball.predict(im, conf=0.25, imgsz=1280, device='cpu', verbose=False)[0]
            bt = (time.perf_counter()-t)*1000
            bd = result.boxes.data.cpu().numpy()
            k, s = k[0], s[0]
            rows.append({'clip':clip,'frame':fi,'time_s':fi/fps,'warmup':int(j<3),
                         'det_ms':dt,'pose_ms':pt,'ebard_ms':bt,
                         'body_coverage_03':float(np.mean(s[:17]>=.3)),
                         'left_hand_coverage_03':float(np.mean(s[91:112]>=.3)),
                         'right_hand_coverage_03':float(np.mean(s[112:133]>=.3)),
                         'bbox_height':float(bbox[3]-bbox[1])})
            predictions.append({'clip':clip,'frame':fi,'bbox':bbox.tolist(),
                                'keypoints':k.tolist(),'scores':s.tolist(),'ebard':bd.tolist()})
            out = draw_skeleton(im.copy(), k[None], s[None], kpt_thr=.3)
            cv2.rectangle(out, tuple(bbox[:2].astype(int)), tuple(bbox[2:4].astype(int)), (255,255,0),2)
            for b in bd:
                name = ball.names[int(b[5])]
                if 'ball' in name.lower():
                    cv2.rectangle(out, tuple(b[:2].astype(int)), tuple(b[2:4].astype(int)), (0,0,255),2)
                    cv2.putText(out,f'{name} {b[4]:.2f}',tuple(b[:2].astype(int)),0,.5,(0,0,255),1)
            cv2.putText(out,f'clip {clip} frame {fi} | CPU | keypoint score >= .3', (15,25),0,.65,(0,255,255),2)
            writer.write(out)
            if j in [0,6,12,18,24]:
                cv2.imwrite(str(args.out/f'overlay_{clip}_{fi}.jpg'),out)
            print(clip,fi, 'ms', round(dt),round(pt),round(bt), flush=True)
        writer.release()
        cap.release()
    with (args.out/'frames.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    (args.out/'predictions.json').write_text(json.dumps(predictions))
    (args.out/'environment.json').write_text(json.dumps(meta,indent=2))


if __name__ == '__main__':
    main()
