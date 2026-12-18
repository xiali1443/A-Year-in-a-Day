"""Actual-rendered-frame time-change comparison. Not subjective comfort rating.
Local-only isomorphic inputs to baseline/candidate. See docs/qa-time-comfort-plan.md.
"""
from __future__ import annotations
import argparse,base64,csv,io,json,math,os,pathlib,statistics,time
from typing import Any
from functools import partial
import numpy as np
from PIL import Image,ImageDraw
from playwright.sync_api import sync_playwright,expect
from browser_qa import ARGS,ROOT,serve,run,wait,chapter,click,next_,assert_
try:
    from theme_browser_qa import info as theme_info
except ImportError:
    theme_info=None

LINEAR=np.array([((i/255+.055)/1.055)**2.4 if i/255>.04045 else i/3294.6 for i in range(256)],dtype=np.float32)

def read_state(page):
    return page.evaluate("""()=>{const r=document.querySelector('[data-testid=timeline-range]'),e=document.querySelector('.experience'),s=document.querySelector('.window-scene'),q=k=>document.querySelector(k)?.innerText;
      const vars=getComputedStyle(e);return {selected:r?.value,aria:r?.getAttribute('aria-valuetext'),current:q('[data-testid=current-hour]'),sceneClock:q('.scene-clock'),sceneHour:s?.dataset.sceneHour,visualHour:e.style.getPropertyValue('--active-hour'),selectedAttr:e.dataset.selectedHour,scrubbing:e.dataset.scrubbing,themeTransitioning:e.dataset.themeTransitioning,visualPending:e.dataset.visualPending,sceneTransitioning:s?.dataset.sceneTransitioning,paper:vars.getPropertyValue('--day-paper').trim(),shell:vars.getPropertyValue('--theme-bg').trim(),scrollY:window.scrollY,motion:s?.dataset.motionActive}}""")

def geometry(page):
    return page.evaluate("""()=>{const box=s=>{const x=document.querySelector(s).getBoundingClientRect();return {x:x.x,y:x.y,w:x.width,h:x.height}};return {w:innerWidth,h:innerHeight,scene:box('.scene-frame'),paper:box('.paper'),range:box('[data-testid=timeline-range]')}}""")

def start_timeline(page):
    click(page,'start-demo');chapter(page,1);next_(page,2);next_(page,3)
    expect(page.locator('.window-scene')).to_have_attribute('data-scene-ready','true',timeout=15000)
    wait(page,'timeline-range').scroll_into_view_if_needed()
    page.wait_for_timeout(400)

def select_hour(page,h):
    # Native clickable visible chart controls, not app internals.
    click(page,f'hour-{h}')

def expect_selected(page,h):
    expect(wait(page,'current-hour')).to_contain_text(f'{h:02}:00')
    expect(wait(page,'timeline-range')).to_have_value(str(h))

def wait_final(page,h,ms=1300):
    expect_selected(page,h)
    start=time.monotonic();initial=read_state(page)
    if 'visualPending' in initial:
        # Bound per-delivered-frame fade progress; a stalled renderer may
        # extend nominal duration instead of catching up with a flash.
        predicate="h=>{const e=document.querySelector('.experience'),s=document.querySelector('.window-scene');return e.dataset.visualPending==='false'&&e.dataset.themeTransitioning==='false'&&s.dataset.sceneTransitioning==='false'&&document.querySelector('.scene-clock').innerText===h;}"
        page.wait_for_function(predicate,arg=f'{h:02}:00',timeout=4000)
        settle=(time.monotonic()-start)*1000
        remaining=ms-settle
        if remaining>0:page.wait_for_timeout(remaining)
    else:
        page.wait_for_timeout(ms);settle=None
    expect(page.locator('.scene-clock')).to_have_text(f'{h:02}:00',timeout=4000)
    q=read_state(page);q['settleWaitMs']=settle
    if 'visualPending' in q:
        assert_(q['visualPending']=='false' and q['themeTransitioning']=='false' and q.get('sceneTransitioning','false')=='false',f'latest target {h} still transitioning: {q}')
    return q

class Trace:
    def __init__(self,page,out,label):
        self.page=page;self.out=out;self.label=label;self.frames=[];self.events=[];self.states=[]
        self.dir=out/label;self.dir.mkdir(parents=True,exist_ok=True)
        self.session=None;self.start=0;self.geom=geometry(page)
    def begin(self):
        self.session=self.page.context.new_cdp_session(self.page)
        self.start=time.time()
        def frame(v):
            received=time.time()
            self.frames.append({'t':v.get('metadata',{}).get('timestamp',received),'received':received,'data':v['data']})
            try:self.session.send('Page.screencastFrameAck',{'sessionId':v['sessionId']})
            except Exception:pass
        self.session.on('Page.screencastFrame',frame)
        self.session.send('Page.startScreencast',{'format':'jpeg','quality':78,'maxWidth':720,'maxHeight':560,'everyNthFrame':1})
        self.page.wait_for_timeout(250)
        self.marker('trace-start')
    def marker(self,event,**values):
        self.events.append({'ms':(time.time()-self.start)*1000,'event':event,**values})
    def state(self,event,**values):
        self.states.append({'ms':(time.time()-self.start)*1000,'event':event,**values,**read_state(self.page)})
    def screenshot(self,label):
        path=self.dir/f'{label}.png'
        self.page.screenshot(path=str(path),full_page=False);return str(path)
    def finish(self):
        self.marker('trace-end')
        if self.session:
            self.session.send('Page.stopScreencast');self.session.detach()
        times=[]
        for v in self.frames:
            t=(v['t']-self.start)*1000
            # Chromium metadata is epoch seconds; fallback to host receipt only
            # when an unsupported renderer timestamp is visibly out of range.
            if abs(t)>60000:t=(v['received']-self.start)*1000
            times.append(t)
        rows=[]
        sample_images=[]
        for i,(v,t) in enumerate(zip(self.frames,times)):
            raw=base64.b64decode(v['data'])
            path=self.dir/f'frame-{i:04}.jpg';path.write_bytes(raw)
            im=Image.open(io.BytesIO(raw)).convert('RGB');a=np.asarray(im)
            lum=(LINEAR[a[...,0]]*.2126+LINEAR[a[...,1]]*.7152+LINEAR[a[...,2]]*.0722)
            hh,ww=lum.shape;scx=ww/self.geom['w'];scy=hh/self.geom['h']
            def sample(x,y,w,h):
                x0=max(0,int(x*scx));y0=max(0,int(y*scy));x1=min(ww,max(x0+1,math.ceil((x+w)*scx)));y1=min(hh,max(y0+1,math.ceil((y+h)*scy)))
                patch=lum[y0:y1,x0:x1]
                return float(np.mean(patch)) if patch.size else None
            bb=self.geom['paper'];ss=self.geom['scene']
            # Shell border strips are deliberately free of report/scene. On
            # mobile sample narrow edges only; text/icons not included.
            shell_w=45 if self.geom['w']>500 else 8
            sh1=sample(0,80,shell_w,self.geom['h']-110);sh2=sample(self.geom['w']-shell_w,80,shell_w,self.geom['h']-110)
            row={'frame':i,'ms':t,'full':float(lum.mean()),'shell':(sh1+sh2)/2 if sh1 is not None and sh2 is not None else None,
                 'paper':sample(bb['x']+10,bb['y']+10,max(2,bb['w']-20),max(2,bb['h']-20)),
                 'scene':sample(ss['x']+4,ss['y']+4,max(2,ss['w']-8),max(2,ss['h']*.8-4)),
                 # Upper/middle paper border strips avoid content, used for
                 # isolated material change and avoid averages masking polarity.
                 'material':sample(bb['x']+12,bb['y']+12,7,max(2,bb['h']-24))}
            rows.append(row)
        def quantile(values,p):return float(np.quantile(values,p)) if values else 0
        def metrics(frames):
            out={'frames':len(frames),'durationMs':frames[-1]['ms']-frames[0]['ms'] if len(frames)>1 else 0}
            gaps=[b['ms']-a['ms'] for a,b in zip(frames,frames[1:]) if b['ms']>a['ms']]
            out['gapMedianMs']=statistics.median(gaps) if gaps else 0
            out['gapP95Ms']=quantile(gaps,.95);out['gapOver120ms']=sum(x>120 for x in gaps)
            for k in ('full','shell','paper','scene','material'):
                pairs=[(b[k]-a[k],b['ms']-a['ms']) for a,b in zip(frames,frames[1:]) if a[k] is not None and b[k] is not None and b['ms']>a['ms']]
                ds=[abs(d) for d,g in pairs];tight=[abs(d) for d,g in pairs if g<=120];big=[d for d,g in pairs if abs(d)>=.10]
                out[k]={'maxAdjacentDelta':max(ds,default=0),'p95AdjacentDelta':quantile(ds,.95),'largeDeltaCountGTE0.10':len(big),'largeDeltaCountGapLE120ms':sum(d>=.1 for d in tight),'maxDeltaGapLE120ms':max(tight,default=0),'largeDeltaReversals':sum(x*y<0 for x,y in zip(big,big[1:]))}
            return out
        segments=[]
        for i,e in enumerate(self.events):
            if e['event']!='segment-start':continue
            end=next((x for x in self.events[i+1:] if x['event']=='segment-end' and x.get('segment')==e.get('segment')),None)
            if not end:continue
            # For boundary jump capture last preceding frame too.
            before=[r for r in rows if r['ms']<e['ms']]
            subset=([before[-1]] if before else [])+[r for r in rows if e['ms']<=r['ms']<=end['ms']]
            detail={'name':e['segment'],'startMs':e['ms'],'endMs':end['ms'],**metrics(subset)}
            press=next((x for x in self.events if e['ms']<=x['ms']<=end['ms'] and x['event']=='pointer-down'),None)
            release=next((x for x in self.events if e['ms']<=x['ms']<=end['ms'] and x['event']=='pointer-release'),None)
            if press and release:
                before_press=[r for r in rows if r['ms']<press['ms']]
                held=([before_press[-1]] if before_press else [])+[r for r in rows if press['ms']<=r['ms']<release['ms']]
                detail['heldPointer']=metrics(held)
                before_release=[r for r in rows if r['ms']<release['ms']]
                after=([before_release[-1]] if before_release else [])+[r for r in rows if release['ms']<=r['ms']<=end['ms']]
                detail['releaseTransition']=metrics(after)
            segments.append(detail)
        result={'label':self.label,'geometry':self.geom,'events':self.events,'states':self.states,'metrics':metrics(rows),'segments':segments,'frames':rows}
        (self.dir/'trace.json').write_text(json.dumps(result,ensure_ascii=False,indent=2))
        if rows:
            with (self.dir/'luminance.csv').open('w',newline='') as f:
                w=csv.DictWriter(f,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)
            # Contact sheet picks actual adjacent high-change frames, plus
            # uniformly spaced samples for chronological inspection.
            chosen={0,len(rows)-1}
            for i in range(1,len(rows)):
                if abs(rows[i]['full']-rows[i-1]['full'])>=.1:chosen.update([i-1,i])
            for i in np.linspace(0,len(rows)-1,min(12,len(rows)),dtype=int):chosen.add(int(i))
            selected=sorted(chosen)
            if len(selected)>30:selected=[selected[j] for j in np.linspace(0,len(selected)-1,30,dtype=int)]
            tilew=250;tileh=182;cols=4
            sheet=Image.new('RGB',(cols*tilew,math.ceil(len(selected)/cols)*(tileh+25)),'#e5e0d8');d=ImageDraw.Draw(sheet)
            for j,i in enumerate(selected):
                im=Image.open(self.dir/f'frame-{i:04}.jpg');im.thumbnail((tilew-6,tileh));x=j%cols*tilew;y=j//cols*(tileh+25)
                d.text((x+2,y),f"{rows[i]['ms']/1000:.2f}s  Y={rows[i]['full']:.3f}",fill='black');sheet.paste(im,(x,y+20))
            sheet.save(self.dir/'contact.jpg',quality=85)
        assert_(len(rows)>3,'screencast did not capture enough actual rendered frames')
        return result

def segment(trace,name,fn):
    trace.marker('segment-start',segment=name)
    trace.state('before-'+name)
    fn()
    trace.state('after-'+name)
    trace.marker('segment-end',segment=name)

def native_drag(page,trace,start,end,touch=False):
    r=wait(page,'timeline-range');box=r.bounding_box();assert_(box,'range missing')
    # Native thumb centers are inset ~13.5 CSS pixels from endpoints.
    # Respect exact range values in both historical builds (23.99)
    # and v1.2 (23). Do not relax held-scene/material checks.
    lo=float(r.get_attribute('min') or 0);hi=float(r.get_attribute('max') or 23.99)
    x0=box['x']+14+(box['width']-28)*(start-lo)/(hi-lo);y=box['y']+box['height']/2
    x1=box['x']+14+(box['width']-28)*(end-lo)/(hi-lo)
    before=read_state(page)
    if touch:
        c=page.context.new_cdp_session(page)
        c.send('Input.dispatchTouchEvent',{'type':'touchStart','touchPoints':[{'x':x0,'y':y,'id':0}]})
        trace.marker('pointer-down',touch=True)
        for i in range(1,23):
            x=x0+(x1-x0)*i/22
            c.send('Input.dispatchTouchEvent',{'type':'touchMove','touchPoints':[{'x':x,'y':y,'id':0}]})
            page.wait_for_timeout(24)
            if i in (6,12,18,22):trace.state('during-scrub',touch=True,step=i)
        trace.marker('pointer-release',touch=True);c.send('Input.dispatchTouchEvent',{'type':'touchEnd','touchPoints':[]});c.detach()
    else:
        page.mouse.move(x0,y);page.mouse.down();trace.marker('pointer-down',touch=False)
        for i in range(1,23):
            page.mouse.move(x0+(x1-x0)*i/22,y);page.wait_for_timeout(24)
            if i in (6,12,18,22):trace.state('during-scrub',touch=False,step=i)
        trace.marker('pointer-release',touch=False);page.mouse.up()
    page.wait_for_timeout(50);trace.state('after-pointer-release',touch=touch)
    if 'scrubbing' in before:
        states=[q for q in trace.states if q['event']=='during-scrub'][-4:]
        assert_(len(states)==4 and all(q['scrubbing']=='true' for q in states),'native gesture did not set active scrub state')
        for q in states:assert_(q['visualHour']==before['visualHour'] and q['paper']==before['paper'] and q['shell']==before['shell'],f'large visual switched mid-gesture {q}')
        assert_(len({q['selected'] for q in states})>=3,'selected hour/readout was not responsive during gesture')
    value=float(r.input_value());assert_(round(value)==value and abs(value-end)<=1,f'drag not committed near target {end}: {value}')
    q=wait_final(page,int(value));trace.state('settled-pointer',target=int(value),settleWaitMs=q.get('settleWaitMs'))

def desktop(page,rec,out,label,touch=False,reduced=False):
    start_timeline(page)
    if reduced:
        click(page,'motion-toggle')
        expect(wait(page,'motion-toggle')).to_have_attribute('aria-pressed','true')
    select_hour(page,22);wait_final(page,22)
    trace=Trace(page,out,label)
    rec['shots'].append(trace.screenshot('initial-night'))
    trace.begin()
    def target(h):
        trace.marker('select-hour',target=h);select_hour(page,h);trace.state('immediately-after-select',target=h);assert_(float(read_state(page)['selected'])==h,'data readout not responsive to native chart tap');q=wait_final(page,h);trace.state('settled-target',target=h,settleWaitMs=q.get('settleWaitMs'))
    try:
        segment(trace,'direct-night-to-dawn',lambda:target(7))
        segment(trace,'direct-dawn-to-night',lambda:target(22))
        segment(trace,'drag-night-to-dawn',lambda:native_drag(page,trace,22,7,touch))
        # normalize exact start if rounding yields neighboring hour.
        select_hour(page,7);wait_final(page,7)
        segment(trace,'drag-dawn-to-night',lambda:native_drag(page,trace,7,22,touch))
        def rapid():
            for h in (7,22,12,18,0,7):
                trace.marker('rapid-target',target=h);select_hour(page,h);trace.state('rapid-selection',target=h);page.wait_for_timeout(120)
            q=wait_final(page,7);trace.state('settled-last-rapid',target=7,settleWaitMs=q.get('settleWaitMs'))
        segment(trace,'rapid-conflicting-targets',rapid)
        select_hour(page,23);wait_final(page,23)
        def midnight():
            trace.marker('midnight-next');click(page,'next-hour');wait_final(page,0,700)
            trace.marker('midnight-prev');click(page,'prev-hour');wait_final(page,23,700)
        segment(trace,'midnight-both-directions',midnight)
        if not touch:
            select_hour(page,21);wait_final(page,21)
            def keys():
                r=wait(page,'timeline-range');r.focus()
                for key,target_h in [('ArrowLeft',20),('ArrowLeft',19),('ArrowRight',20),('ArrowRight',21),('PageDown',17),('PageUp',21)]:
                    trace.marker('keyboard',key=key,target=target_h);r.press(key);trace.state('key-selected',key=key,target=target_h);page.wait_for_timeout(130)
                wait_final(page,21)
            segment(trace,'keyboard-reversal',keys)
        rec['shots'].append(trace.screenshot('final'))
    finally:
        result=trace.finish();rec['actualTrace']={k:result[k] for k in ('label','metrics','segments','states','events','geometry')}
        print(label,'frames',result['metrics']['frames'],'global maxΔ',result['metrics']['full']['maxAdjacentDelta'],'paper maxΔ',result['metrics']['paper']['maxAdjacentDelta'],'large jumps',result['metrics']['full']['largeDeltaCountGTE0.10'],flush=True)
        # Check state stability and preserve actual final provenance (no artificial comfort score).
        assert_(trace.geom['w']==geometry(page)['w'],'viewport width changed during capture')

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--dist',default=str(ROOT/'dist'));ap.add_argument('--output',required=True);ap.add_argument('--only',default='')
    args=ap.parse_args();out=pathlib.Path(args.output);out.mkdir(parents=True,exist_ok=True)
    cases=[('desktop',(1440,960),partial(desktop,touch=False,reduced=False)),('mobile-touch',(390,844),partial(desktop,touch=True,reduced=False)),('reduced-motion',(390,844),partial(desktop,touch=True,reduced=True))]
    reports=[]
    with serve(pathlib.Path(args.dist).resolve()) as base,sync_playwright() as p:
        browser=p.chromium.launch(headless=True,executable_path=os.environ.get('CHROMIUM_PATH'),args=ARGS)
        for label,v,fn in cases:
            if args.only and label not in args.only.split(','):continue
            reports.append(run(browser,base,out,label,v,fn))
        browser.close()
    (out/'comfort-results.json').write_text(json.dumps(reports,ensure_ascii=False,indent=2))
    bad=[r['label'] for r in reports if not r['completed'] or any(r[k] for k in ('issues','pageerrors','consoleErrors','badResponses','external','requestFailures'))]
    print('FAILURES:',bad);return int(bool(bad))
if __name__=='__main__':raise SystemExit(main())
