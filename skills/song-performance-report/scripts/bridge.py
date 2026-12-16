"""Import only explicitly reviewed intervals from one continuous Vocal Scope edit."""
import argparse
import csv
import json
from pathlib import Path
from study import digest, grid, ensure, words, finite


def read(p):
    return json.loads(p.read_text(encoding='utf8'))


def transfer(film, sheet, work, approval):
    info = read(work/'analysis.json')
    meta = read(film/'summary.json')
    take = read(sheet)
    record = read(approval)
    frames = film/'frames.csv'
    ensure(info['id']==meta.get('source_sha256')==record['source_id'], 'Source mismatch. Remeasure the original with hashes.')
    ensure(digest(frames)==meta.get('frames_sha256')==record['frames_sha256'], 'Measurement has changed.')
    ensure(digest(sheet)==record['sheet_sha256'], 'Recheck the edited cue sheet.')
    start,end = meta['source_seconds']
    ensure(0<=start<end<=info['duration']+.000001 and abs(start-take['start'])<1e-6 and
           abs(end-start-take['duration'])<1e-6 and meta['hop_ms']==5,
           'Align the same continuous edit on the original media clock.')
    ensure(abs(start*200-round(start*200))<1e-6, 'Use a 5 ms origin, no implicit shifting.')
    allowed = set()
    last = start
    for span in record['spans']:
        a,b = span['range']
        words(span,'basis')
        ensure(finite(a) and finite(b) and last<=a<b<=end, 'Order review spans in original seconds within the edit.')
        allowed.update(grid(a,b,200))
        last = b
    for key in ('mute_pitch','breaths'):
        for a,b in take.get(key,[]):
            ensure(0<=a<b<=end-start+1e-7, 'Invalid edit mask.')
            allowed.difference_update(grid(start+a,start+b,200))
    accepted=[]
    with frames.open(encoding='utf-8-sig') as f:
        rows=list(csv.DictReader(f))
    ensure(len(rows)==meta['frames']==len(grid(start,end,200)), 'Incomplete measurement.')
    for i,row in enumerate(rows):
        key = round(200*start)+i
        ensure(abs(float(row['source_s'])*200-key)<1e-5 and
               abs(float(row['relative_s'])*200-i)<1e-5, 'Wrong source or edit clock.')
        if key in allowed and row['f0_hz']:
            hz = float(row['f0_hz'])
            ensure(30<hz<2200,'Check frequency.')
            accepted.append([row['source_s'],hz])
    ensure(accepted, 'No accepted pitch. Use a report without a contour.')
    output = work/'reviewed.csv'
    proof = work/'reviewed.json'
    ensure(not output.exists() and not proof.exists(),'Preserve earlier reviews. Use a new work folder.')
    with output.open('x', encoding='utf8',newline='') as f:
        w=csv.writer(f)
        w.writerow(['source_s','f0_hz'])
        w.writerows(accepted)
    evidence = dict(source_id=info['id'],sha256=digest(output),step_ms=5,spans=record['spans'],
                    frames_sha256=meta['frames_sha256'],sheet_sha256=record['sheet_sha256'])
    with proof.open('x', encoding='utf8') as f:
        json.dump(evidence,f,ensure_ascii=False,indent=2)
    print(len(accepted),'reviewed samples. Use reviewed.csv and reviewed.json for the profile track. See references/profile.md.')


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    for arg in ('film','sheet','work','approval'):
        cli.add_argument(arg,type=Path)
    args=cli.parse_args()
    try:
        transfer(args.film,args.sheet,args.work,args.approval)
    except (KeyError,ValueError,TypeError,OSError) as err:
        cli.error(str(err))
