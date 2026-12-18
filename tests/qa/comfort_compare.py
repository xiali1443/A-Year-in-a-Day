"""Compare same native input sequence actual frame-luminance traces.
No invented comfort rating; explicitly retain capture frame gaps and reduced-motion policy.
"""
import argparse,json,pathlib
import numpy as np

ROLES=('full','paper','shell','scene','material')
def compare_rows(rows):
    out={}
    for k in ROLES:
        pairs=[(b[k]-a[k],b['ms']-a['ms']) for a,b in zip(rows,rows[1:]) if a[k] is not None and b[k] is not None and b['ms']>a['ms']]
        ds=[abs(d) for d,g in pairs];vals=[r[k] for r in rows if r[k] is not None]
        out[k]={'maxDelta':max(ds,default=0),'largeJumps':sum(x>=.10 for x in ds),'largeJumpsGapAtMost120ms':sum(abs(d)>=.10 and g<=120 for d,g in pairs),'range':max(vals)-min(vals) if vals else 0}
    return out
def held(tr):
    out=[]
    for i,e in enumerate(tr['events']):
        if e['event']!='pointer-down':continue
        release=next((r for r in tr['events'][i+1:] if r['event']=='pointer-release'),None)
        if not release:continue
        rows=tr['frames'];previous=[r for r in rows if r['ms']<e['ms']]
        chosen=previous[-1:]+[r for r in rows if e['ms']<=r['ms']<release['ms']]
        out.append(compare_rows(chosen))
    return out
def main():
    a=argparse.ArgumentParser();a.add_argument('baseline');a.add_argument('candidate');a.add_argument('--output',required=True);x=a.parse_args()
    b=pathlib.Path(x.baseline);c=pathlib.Path(x.candidate);allrows={};flags=[]
    for label in ('desktop','mobile-touch','reduced-motion'):
        old=json.loads((b/label/'trace.json').read_text());new=json.loads((c/label/'trace.json').read_text())
        previous=old['metrics'];latest=new['metrics']
        segments={}
        for o,n in zip(old['segments'],new['segments']):
            assert o['name']==n['name']
            segments[o['name']]={'baseline':{k:o[k] for k in ROLES},'candidate':{k:n[k] for k in ROLES}}
        hold_before,hold_after=held(old),held(new)
        settlements=[r.get('settleWaitMs') for r in new['states'] if r.get('settleWaitMs') is not None]
        if label!='reduced-motion':
            for name in ('direct-night-to-dawn','direct-dawn-to-night'):
                v=segments[name]['candidate']['full']['maxAdjacentDelta']
                if v>=.10:flags.append(f'{label} {name} full-screen max adjacent raster delta {v:.4f} >= .10')
            if latest['full']['largeDeltaCountGTE0.10']>=previous['full']['largeDeltaCountGTE0.10']:
                flags.append(label+' full-screen jump count not reduced')
        for n,h in enumerate(hold_after,1):
            if h['material']['range']>.03 or h['scene']['range']>.03 or h['full']['largeJumps']>0:
                flags.append(f'{label} drag {n} held visuals not stable: {h}')
        allrows[label]={'baseline':previous,'candidate':latest,'segments':segments,'dragHeldBaseline':hold_before,'dragHeldCandidate':hold_after,'settleWaitMs':settlements}
    out={'criteriaFlags':flags,'comparison':allrows}
    pathlib.Path(x.output).write_text(json.dumps(out,indent=2,ensure_ascii=False))
    for label,row in allrows.items():
        o,n=row['baseline'],row['candidate']
        print(label,'frames',o['frames'],'→',n['frames'],'full max',round(o['full']['maxAdjacentDelta'],3),'→',round(n['full']['maxAdjacentDelta'],3),'jumps',o['full']['largeDeltaCountGTE0.10'],'→',n['full']['largeDeltaCountGTE0.10'],'held shell',[(round(x['shell']['range'],3),x['full']['largeJumps']) for x in row['dragHeldCandidate']])
    print('FLAGS',flags)
    return int(bool(flags))
if __name__=='__main__':raise SystemExit(main())
