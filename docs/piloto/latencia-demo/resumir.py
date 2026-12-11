import csv
import json
from pathlib import Path
from statistics import median

root = Path(__file__).resolve().parent / 'serie'
rows = []
verdicts = []

def records(folder, name):
    path = folder / f'{name}.jsonl'
    return [json.loads(line) for line in path.read_text(encoding='utf-8').splitlines()] if path.exists() else []

for device in ('cuda', 'cpu'):
    for count in (1, 2):
        folder = root / f'{device}-{count}'
        browser = records(folder, 'navegador')
        stages = records(folder, 'etapas')
        checks = records(folder, 'chequeos')
        if len(browser) == len(stages) == len(checks) == 3:
            assert [entry['i'] for entry in browser] == [0, 1, 2], folder
        for app, server, outcomes in zip(browser, stages, checks):
            assert len(server['camaras']) == len(outcomes['camaras']) == count, folder
            assert abs(outcomes['segundos'] - server['servidor']) < 1, folder
            row = {'dispositivo': device, 'camaras': count, 'corrida': app['i'] + 1, 'tiro': app['shot'],
                   'navegador_s': app['segundos'], 'servidor_s': server['servidor']}
            for camera in server['camaras']:
                stages_for_camera = camera['segundos']
                assert len(stages_for_camera) == 7, (folder, stages_for_camera)
                for stage, seconds in stages_for_camera.items():
                    row[stage] = round(row.get(stage, 0) + seconds, 4)
            rows.append(row)
            verdicts.append({'dispositivo': device, 'camaras': count, 'corrida': app['i'] + 1,
                             'tiro': app['shot'], 'por_camara': outcomes['camaras']})
        if browser:
            values = [entry['segundos'] for entry in browser]
            later = f'{median(values[1:]):.2f}' if len(values) > 1 else '—'
            print(f'{device}, {count}: n={len(values)}, primero={values[0]:.2f}, siguientes={later} {values}')

if rows:
    with (root / 'por-corrida.csv').open('w', newline='', encoding='utf-8') as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    (root / 'chequeos.json').write_text(json.dumps(verdicts, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
