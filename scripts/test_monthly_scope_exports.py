"""A historical scope and a later supplement must export separate ledgers."""
import csv
import sys
import tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts.monthly_digest import export_ledgers

with tempfile.TemporaryDirectory() as directory:
    export_ledgers(directory)
    path=Path(directory)
    def count(name):
        with (path/name).open(encoding='utf-8-sig',newline='') as stream:
            return len(list(csv.reader(stream)))-1
    old='ic-2026-11-reviewed-20261124-v1-materials.csv'
    new='ic-2026-11-reviewed-20261124-v2-materials.csv'
    close='ic-2026-11-reviewed-20261130-v3-materials.csv'
    revision='ic-2026-11-reviewed-20261201-v4-materials.csv'
    assert count(old)==649 and count(new)==654 and count(close)==count(revision)==658
    merged='ic-2026-11-reviewed-20261201-v5'
    assert count(merged+'-materials.csv')==838
    with (path/(merged+'-coverage.csv')).open(encoding='utf-8-sig',newline='') as stream:
        backfill=[row for row in csv.reader(stream) if row[3]=='dated_recommendation_list']
    assert [row[4] for row in backfill]==['50','50','22','0','0','50']
    assert all(row[0].endswith(f'2026-11-{day}') for day,row in enumerate(backfill,start=25))
    assert (path/'2026-11-materials.csv').read_bytes()==(path/old).read_bytes()
    print('PASS: original and supplemental scope ledgers remain separate; historical path remains v1')
