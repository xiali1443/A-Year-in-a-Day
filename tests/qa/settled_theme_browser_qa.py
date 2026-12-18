"""v1.1.1 settled-theme and live contrast regression.
Large visuals intentionally hold during native scrub. Exact final anchors and
real intermediate *committed direct fade* are tested instead of old raw hour
instantaneous visual updates.
"""
from __future__ import annotations
import argparse,json,os,pathlib,time
from functools import partial
from playwright.sync_api import sync_playwright,expect
import theme_browser_qa as theme
from browser_qa import ARGS,ROOT,serve,run,wait,chapter,click,next_,verify_hour,assert_,capture
from theme_browser_qa import assert_sample,verify_palette,rendered_pixels,verify_rendered_contrast,contrast,ANCHORS,rgb,dist

def settled_raw(page,h):
    # Existing export and dark-data helper flows use integer hours. Use the
    # same real chart control as the person, then require complete settling.
    n=round(h)%24;click(page,f'hour-{n}');verify_hour(page,n)

theme.raw_hour=settled_raw

def start_probe(page):
    page.evaluate("""()=>{const q=[],e=document.querySelector('.experience'),s=document.querySelector('.window-scene');let active=true;
      function pick(sel){const x=document.querySelector(sel);return x?getComputedStyle(x).color:null}
      function tick(ts){if(!active)return;const a=getComputedStyle(e);
        const v=k=>a.getPropertyValue(k).trim(),bar=document.querySelector('.hour-mark.active .bar');
        q.push({ts,selected:e.dataset.selectedHour,visualHour:e.style.getPropertyValue('--active-hour'),pending:e.dataset.visualPending,transition:e.dataset.themeTransitioning,sceneTransition:s.dataset.sceneTransitioning,sceneMotion:s.dataset.motionActive,scrub:e.dataset.scrubbing,paper:v('--day-paper'),paperGlow:v('--theme-paper-glow'),shell:v('--theme-bg'),shellGlow:v('--theme-glow'),edge:v('--theme-edge'),ink:pick('.paper h2'),clock:pick('.current-time'),label:pick('.range-label'),shellInk:pick('.wordmark'),active:bar?getComputedStyle(bar).backgroundColor:null,sceneY:document.querySelector('.scene-frame').getBoundingClientRect().top});
        requestAnimationFrame(tick)
      }
      window.__qaStopThemeProbe=()=>{active=false;return q};requestAnimationFrame(tick)
    }""")

def stop_probe(page,rec):
    rows=page.evaluate("window.__qaStopThemeProbe()")
    rec['liveTransitionFrames']=rows
    minima={}
    for role,backgrounds,threshold in [('ink',('paper','paperGlow'),4.5),('clock',('paper','paperGlow'),4.5),('label',('paper','paperGlow'),4.5),('shellInk',('shell','shellGlow','edge'),4.5),('active',('paper','paperGlow'),3)]:
        values=[(min(contrast(r[role],r[b]) for b in backgrounds),r['ts'],r['selected']) for r in rows if r[role]]
        minimum,ts,h=min(values);minima[role]={'minRatio':minimum,'ts':ts,'selected':h}
        assert_(minimum>=threshold-.025,f'live {role} contrast {minimum:.3f} below {threshold} at selected {h}')
    rec['liveContrastMinima']=minima
    rec['transitionFrames']=sum(r['transition']=='true' for r in rows)
    rec['sceneTransitionFrames']=sum(r['sceneTransition']=='true' for r in rows)
    assert_(rec['transitionFrames']>=8 and rec['sceneTransitionFrames']>=8,'timed direct visual crossfade not observed')
    rec['sceneYDrift']=max(r['sceneY'] for r in rows)-min(r['sceneY'] for r in rows)
    assert_(rec['sceneYDrift']<=1.5,f'geometry drift during fade {rec["sceneYDrift"]}')
    return rows

def settled_timeline(page,rec,out,label,thorough):
    theme.start_timeline(page)
    root=page.get_by_test_id('experience')
    assert_(root.get_attribute('data-visual-pending') is not None,'not new settled visual contract')
    anchor={}
    for h in ANCHORS:
        settled_raw(page,h)
        q=assert_sample(page,rec,str(h));anchor[h]=q
        capture(page,rec,out,f'{label}-anchor-{h:02}',True,False)
        q['renderedPixels']=rendered_pixels(rec['shots'][-1],q);verify_rendered_contrast(q,rec)
        # Real keyboard focus and next-hour action; after settle actual focus
        # remains visible and contrast measured at that hour.
        r=wait(page,'timeline-range');r.focus();r.press('ArrowRight');verify_hour(page,(h+1)%24)
        assert_sample(page,rec,f'{h} keyboard focus')
    verify_palette(anchor)
    if thorough:
        for h in (0,5,10,16,19,20,21,23):
            settled_raw(page,h);assert_sample(page,rec,f'settled hour {h}')
    # Live, frame-level normal-mode transitions including competing targets.
    settled_raw(page,22);start_probe(page)
    try:
        for h in (7,22):
            click(page,f'hour-{h}');verify_hour(page,h)
        for h in (7,22,12,18,0,7):
            click(page,f'hour-{h}');page.wait_for_timeout(110)
        verify_hour(page,7)
        # Keyboard reversal crosses the contrast polarity boundary.
        settled_raw(page,21)
        r=wait(page,'timeline-range');r.focus()
        for k in ('ArrowLeft','ArrowLeft','ArrowRight','ArrowRight','PageDown','PageUp'):
            r.press(k);page.wait_for_timeout(150)
        verify_hour(page,21)
        # Midnight after a committed night selection.
        settled_raw(page,23);click(page,'next-hour');verify_hour(page,0);click(page,'prev-hour');verify_hour(page,23)
    finally:
        stop_probe(page,rec)
    if thorough:
        for h in ANCHORS:
            settled_raw(page,h);theme.modal_check(page,rec,out,label,h)
    else:
        settled_raw(page,22);theme.modal_check(page,rec,out,label,22)
    # Reduced motion results in immediate final state rather than animated
    # material/scene fade; using direct hour control preserves exact palettes.
    click(page,'motion-toggle');expect(wait(page,'motion-toggle')).to_have_attribute('aria-pressed','true')
    for h in ANCHORS:
        click(page,f'hour-{h}');verify_hour(page,h);assert_sample(page,rec,f'{h} reduced motion')
        expect(root).to_have_attribute('data-theme-transitioning','false')
        expect(page.locator('.window-scene')).to_have_attribute('data-scene-transitioning','false')
        expect(page.locator('.window-scene')).to_have_attribute('data-motion-active','false')
    for key in ('scene','paper','bars','slider'):
        widths=[q['rects'][key]['width'] for q in anchor.values()]
        assert_(max(widths)-min(widths)<=1.5,f'{key} width shift {widths}')
    rec['anchorThemes']={str(h):q['vars'] for h,q in anchor.items()}

def hidden_scene_pause(page,rec,out,label):
    theme.start_timeline(page);settled_raw(page,18);next_(page,4);next_(page,5)
    # Let Vue's out-in chapter animation and afterChapterEnter mobile scroll
    # reset finish before deliberately constructing an offscreen condition.
    page.wait_for_timeout(750)
    # A narrow real viewport puts the tall memory form below the offscreen
    # scenic panel. Trigger a committed memory change, immediately scroll to
    # bottom (as Playwright/user does to the save action), and verify the
    # documented IntersectionObserver pause instead of waiting forever hidden.
    from browser_qa import set_range
    set_range(page,'memory-range',22)
    page.evaluate("window.scrollTo({top:document.documentElement.scrollHeight,behavior:'instant'})")
    scene=page.locator('.window-scene')
    expect(scene).to_have_attribute('data-scene-transitioning','true',timeout=2500)
    geom=lambda:scene.evaluate("(e)=>{const r=e.getBoundingClientRect();return {y:r.y,bottom:r.bottom,viewport:innerHeight,scrollY,visible:Math.max(0,Math.min(r.bottom,innerHeight)-Math.max(r.y,0))}}")
    before=geom();assert_(before['visible']==0,f'could not reproduce wholly offscreen scene {before}')
    c=page.locator('.scene-canvas');import hashlib
    h=lambda:hashlib.sha256(c.evaluate('(x)=>x.toDataURL()').encode()).hexdigest()
    def observation():
        return {'ms':time.monotonic()*1000,'geometry':geom(),'hash':h(),'transition':scene.get_attribute('data-scene-transitioning'),'motion':scene.get_attribute('data-motion-active')}
    observations=[observation()]
    # IntersectionObserver delivery is asynchronous. Preserve initial sample
    # then require stability once browser has delivered the offscreen state.
    page.wait_for_timeout(150);observations.append(observation())
    page.wait_for_timeout(300);observations.append(observation())
    page.wait_for_timeout(350);observations.append(observation())
    rec['offscreenPauseSamples']=observations
    assert_(all(o['geometry']['visible']==0 for o in observations),'scene became visible during offscreen samples')
    assert_(len({o['hash'] for o in observations[1:]})==1,f'offscreen scene raster did not pause after observer delivery: {observations}')
    expect(scene).to_have_attribute('data-scene-transitioning','true')
    expect(scene).to_have_attribute('data-motion-active','false')
    scene.scroll_into_view_if_needed()
    expect(scene).to_have_attribute('data-scene-transitioning','false',timeout=4000)
    expect(scene).to_have_attribute('data-scene-hour','22.000')
    after=geom();h3=h();assert_(after['visible']>0 and h3!=observations[-1]['hash'],'return into view did not resume exact target composition')
    rec['offscreenPauseProof']={'before':before,'after':after,'offscreenHashes':[o['hash'] for o in observations],'settledHash':h3,'targetHour':'22.000'}
    verify_hour(page,22,'memory-hour');capture(page,rec,out,label+'-resumed',True,False)

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--dist',default=str(ROOT/'dist'));ap.add_argument('--output',required=True);ap.add_argument('--only',default='')
    args=ap.parse_args();out=pathlib.Path(args.output);out.mkdir(parents=True,exist_ok=True)
    cases=[('theme-desktop',(1440,960),partial(settled_timeline,thorough=True)),('theme-390',(390,844),partial(settled_timeline,thorough=False)),('theme-320',(320,720),partial(settled_timeline,thorough=False)),('postcard-themes',(390,844),theme.postcard_theme),('dark-data-theme',(390,844),theme.dark_data_theme),('offscreen-pause-resume',(320,568),hidden_scene_pause)]
    results=[]
    with serve(pathlib.Path(args.dist).resolve()) as base,sync_playwright() as p:
        browser=p.chromium.launch(headless=True,executable_path=os.environ.get('CHROMIUM_PATH'),args=ARGS)
        for label,v,fn in cases:
            if args.only and label not in args.only.split(','):continue
            results.append(run(browser,base,out,label,v,fn))
        browser.close()
    (out/'theme-results.json').write_text(json.dumps(results,ensure_ascii=False,indent=2))
    bad=[r['label'] for r in results if not r['completed'] or any(r[k] for k in ('issues','pageerrors','consoleErrors','badResponses','external','requestFailures'))]
    print('FAILURES:',bad);return int(bool(bad))
if __name__=='__main__':raise SystemExit(main())
