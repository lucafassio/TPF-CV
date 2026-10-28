"""Download public assets outside Git and verify the exact measured weights/clips."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import zipfile
import requests

ap=argparse.ArgumentParser()
ap.add_argument('--out',type=Path,required=True)
args=ap.parse_args()
args.out.mkdir(parents=True,exist_ok=True)
expected=json.loads((Path(__file__).resolve().parents[1]/'docs/baselines/environment.json').read_text())
models={
    'ebard.pt': 'https://huggingface.co/GabrieleGiudici/E-BARD-detection-models/resolve/main/BODD_yolov8n_0001.pt',
    'rtmw/end2end.onnx': 'https://download.openmmlab.com/mmpose/v1/projects/rtmw/onnx_sdk/rtmw-dw-x-l_simcc-cocktail14_270e-256x192_20231122.zip',
    'yolox/end2end.onnx': 'https://download.openmmlab.com/mmpose/v1/projects/rtmposev1/onnx_sdk/yolox_m_8xb8-300e_humanart-c2c7a14a.zip'
}
for dest,url in models.items():
    p=args.out/dest
    if not p.exists():
        r=requests.get(url,timeout=180);r.raise_for_status()
        content=r.content
        if url.endswith('.zip'):
            with zipfile.ZipFile(io.BytesIO(content)) as z:
                name=next(n for n in z.namelist() if n.endswith('.onnx'))
                content=z.read(name)
        p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(content)
    if hashlib.sha256(p.read_bytes()).hexdigest()!=expected['model_sha256'][dest]:
        raise RuntimeError(f'Weight changed: {dest}; do not silently compare another model')
for clip in ['17','18']:
    dest=f'bkn-vs-det-0022400861_{clip}.mp4'
    p=args.out/dest
    if not p.exists():
        url=f'https://huggingface.co/datasets/GabrieleGiudici/BARD/resolve/main/bkn-vs-det-0022400861/{clip}.mp4'
        r=requests.get(url,timeout=90);r.raise_for_status();p.write_bytes(r.content)
    if hashlib.sha256(p.read_bytes()).hexdigest()!=expected[clip]['sha256']:
        raise RuntimeError(f'Clip changed: {clip}')
print('Asset hashes verified')
