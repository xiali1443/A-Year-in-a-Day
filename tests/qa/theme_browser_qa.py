"""v1.1 independent actual-browser palette/provenance acceptance.
Uses the v1.0 QA runner observers and local-only isolated production server.
No remote services. CSS contrast is measured from rendered DOM styles against
the actual computed material gradient endpoints, not a physical display test.
"""
from __future__ import annotations
import argparse, json, math, os, pathlib, sys, re
from functools import partial
from PIL import Image, ImageStat
from playwright.sync_api import sync_playwright, expect
from browser_qa import serve, run, ARGS, ROOT, FIX, capture, chapter, click, next_, wait, verify_hour, set_range, postcard, assert_

ANCHORS=(7,12,18,22)
VARS=['--theme-bg','--theme-glow','--theme-edge','--day-paper','--theme-paper-glow','--theme-hover','--theme-thumb','--day-ink','--theme-text','--day-muted','--day-accent','--theme-active','--theme-chart-bottom','--theme-chart-top','--theme-shell-ink','--theme-shell-muted','--theme-shell-accent','--theme-on-accent','--theme-scheme','--theme-shell-scheme','--day-focus','--theme-shell-focus']
SAMPLE_JS=r"""({vars,modal})=>{
 const root=document.querySelector('.experience'), r=getComputedStyle(root), c=document.createElement('canvas');c.width=c.height=1;const ctx=c.getContext('2d',{willReadFrequently:true});
 const rgba=s=>{ctx.clearRect(0,0,1,1);ctx.fillStyle='transparent';ctx.fillStyle=s;ctx.fillRect(0,0,1,1);return [...ctx.getImageData(0,0,1,1).data]};
 const val=n=>r.getPropertyValue(n).trim(), v=Object.fromEntries(vars.map(k=>[k,val(k)]));
 const paper=[val('--day-paper'),val('--theme-paper-glow')], shell=[val('--theme-bg'),val('--theme-glow'),val('--theme-edge')];
 const composite=(f,b)=>f.slice(0,3).map((x,i)=>x*f[3]/255+b[i]*(1-f[3]/255));
 const y=a=>a.slice(0,3).map(n=>{const s=n/255;return s<=.04045?s/12.92:((s+.055)/1.055)**2.4}).reduce((a,n,i)=>a+n*[.2126,.7152,.0722][i],0);
 const ratio=(f,b)=>{const a=y(composite(f,b)),s=y(b);return (Math.max(a,s)+.05)/(Math.min(a,s)+.05)};
 const tests=[];
 const shown=e=>{const x=e.getBoundingClientRect(),s=getComputedStyle(e);return x.width>0&&x.height>0&&s.visibility!=='hidden'&&s.display!=='none'&&!e.disabled};
 const background=(e,base)=>{for(let k=e;k&&k!==root;k=k.parentElement){if(k.matches('.paper,.experience'))break;const bg=getComputedStyle(k).backgroundColor;if(rgba(bg)[3]===255)return [bg]}return base};
 const test=(sel,base,threshold=4.5,pseudo=null,style='color',multiple=false)=>{
  let nodes=[...document.querySelectorAll(sel)].filter(shown);
  if(!multiple)nodes=nodes.slice(0,1);
  for(const e of nodes){let s=getComputedStyle(e,pseudo),fg=s[style],bg=style==="backgroundColor"?base:background(e,base);
    if(pseudo==='::placeholder' && !e.getAttribute('placeholder'))continue;
    const min=Math.min(...bg.map(b=>ratio(rgba(fg),rgba(b))));
    tests.push({selector:sel,style,pseudo,fg,bg,ratio:min,threshold})}
 };
 if(modal){
  for(const sel of ['.import-dialog h2','.import-dialog .eyebrow','.import-dialog .chapter-lede','.import-tabs button','.import-fields label','.import-fields p','.import-fields input','.import-fields select','.file-input-row>span','.upload-button','.import-sheet .range-label','.import-sheet textarea','.template-links button','.import-preview b','.import-preview span','.import-preview li','.checkbox-row','.import-error','.import-actions button','.import-sheet>.plain-link','.import-dialog .close-button']){
   test(sel,paper,4.5,null,'color',true)
  }
  test('.import-dialog input[placeholder],.import-dialog textarea[placeholder]',paper,4.5,'::placeholder','color',true);
 }else{
  for(const sel of ['.wordmark','.wordmark small','.header-center','.import-shortcut','.scene-bookmark','.site-footer'])test(sel,shell)
  test('.utility-bar .icon-button',shell,3,null,'color',true);
  for(const sel of ['.paper .eyebrow','.source-badge','.chapter-body h2','.chapter-lede','.current-time','.timeline-heading>span:last-child','.timeline-heading small','.timeline-ticks span','.range-label','.hour-controls>span','.hour-controls button','.hour-detail small','.hour-detail b','.hour-detail span','.paper-note','.footer-meta','.nav-arrow','.memory-clock','.memory-clock span','.memory-form label','.memory-form select','.memory-form textarea','.character-count','.primary-button','.postcard-actions button','.fineprint','.track-copy h3','.track-copy p','.track-copy small','.artist-row span']){
   test(sel,paper,4.5,null,'color',true)
  }
  test('.hour-mark.active .bar',paper,3,null,'backgroundColor');
  test('.hour-controls .outline-button',paper,3,null,'borderTopColor');
  test('.nav-arrow',paper,3,null,'borderTopColor');
  // Actual chart gradient ends, not only variables.
  let bar=document.querySelector('.hour-mark:not(.active) .bar');if(bar){
   const im=getComputedStyle(bar).backgroundImage;
   for(const m of im.matchAll(/rgba?\([^)]*\)/g))tests.push({selector:'inactive chart gradient',style:'backgroundImage',fg:m[0],bg:paper,ratio:Math.min(...paper.map(b=>ratio(rgba(m[0]),rgba(b)))),threshold:3});
  }
 }
 let active=document.activeElement;if(active&&active.matches(':focus-visible')&&shown(active)){
  let ac=getComputedStyle(active),base=active.closest('.masthead')?shell:paper;
  if(ac.outlineStyle!=='none' && parseFloat(ac.outlineWidth)>0){
   const color=ac.outlineColor;tests.push({selector:'focus '+(active.getAttribute('data-testid')||active.className),style:'outlineColor',fg:color,bg:base,ratio:Math.min(...base.map(b=>ratio(rgba(color),rgba(b)))),threshold:3})
  }else tests.push({selector:'focus '+active.tagName,style:'outlineWidth',ratio:0,threshold:3,fg:ac.outlineStyle,bg:base});
 }
 const rect=s=>{let e=document.querySelector(s);if(!e)return null;let b=e.getBoundingClientRect();return {x:b.x,y:b.y,width:b.width,height:b.height}};
 return {vars:v,actual:{shell:getComputedStyle(root).backgroundColor,shellImage:r.backgroundImage,paperImage:getComputedStyle(document.querySelector('.paper')).backgroundImage,dialog:modal?getComputedStyle(document.querySelector('.import-dialog')).backgroundColor:null},tests,rects:{scene:rect('.scene-frame'),paper:rect('.paper'),bars:rect('.hour-bars'),slider:rect('.time-range')},scrollY,docWidth:document.documentElement.scrollWidth,viewport:innerWidth,themeHour:r.getPropertyValue('--active-hour'),sceneHour:document.querySelector('.window-scene')?.dataset.sceneHour};
}"""
def info(page,modal=False):return page.evaluate(SAMPLE_JS,{'vars':VARS,'modal':modal})
def rgb(s):
    if isinstance(s,(tuple,list)):return tuple(s[:3])
    if s.startswith('#'):return tuple(int(s.lstrip('#')[i:i+2],16) for i in (0,2,4))
    return tuple(float(x) for x in re.findall(r'[0-9.]+',s)[:3])
def luminance(s):
    a=[x/255 for x in rgb(s)]
    return sum((x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4)*w for x,w in zip(a,(.2126,.7152,.0722)))
def contrast(f,b):
    a,c=luminance(f),luminance(b)
    return (max(a,c)+.05)/(min(a,c)+.05)
def dist(a,b):return math.dist(a,b)
def assert_sample(page,rec,tag,modal=False):
    q=info(page,modal);q['tag']=tag
    rec.setdefault('themeSamples',[]).append(q)
    for t in q['tests']:
        if t['ratio']<t['threshold']-.025:rec['issues'].append(f"{tag}: {t['selector']} {t['style']} {t['ratio']:.3f} < {t['threshold']} ({t['fg']} vs {t['bg']})")
    assert_(q['docWidth']<=q['viewport']+2,f'{tag} viewport overflow {q["docWidth"]}')
    assert_(q['vars']['--day-paper'].startswith('#'),f'{tag} no applied theme vars')
    return q

def start_timeline(page):
    click(page,'start-demo');chapter(page,1);next_(page,2);next_(page,3)
    expect(page.locator('.window-scene')).to_have_attribute('data-scene-ready','true',timeout=15000)
    wait(page,'timeline-range').scroll_into_view_if_needed();page.wait_for_timeout(350)

def raw_hour(page,h):
    loc=wait(page,'timeline-range')
    loc.evaluate("(el,n)=>{el.value=String(n);el.dispatchEvent(new Event('input',{bubbles:true}))}",h)
    page.wait_for_timeout(35)

def verify_palette(anchor):
    a={h:rgb(q['vars']['--day-accent']) for h,q in anchor.items()}
    d,n,s,k=[a[h] for h in ANCHORS]
    assert_(d[2]>d[0] and d[2]>=d[1],f'dawn not blue {d}')
    assert_(n[1]>n[0] and n[1]>n[2],f'noon not jade {n}')
    assert_(s[0]>s[1]>s[2],f'dusk not terracotta {s}')
    assert_(k[0]>k[1]>k[2],f'night not gold {k}')
    assert_(min(rgb(anchor[22]['vars']['--day-paper']))<75 and max(rgb(anchor[22]['vars']['--day-paper']))<100,'night paper not dark')
    for h in (7,12,18):assert_(min(rgb(anchor[h]['vars']['--day-paper']))>200,f'light {h} paper dark')
    # Rendered pixel evidence rather than requiring a specific CSS implementation:
    # a compositor-layer optimization may keep the underlying background style
    # constant while visible material colors still change correctly.
    assert_(len({tuple(q['renderedPixels']['shell']) for q in anchor.values()})==4,'actual shell pixels not changing')
    assert_(len({tuple(q['renderedPixels']['paper']) for q in anchor.values()})==4,'actual paper pixels not changing')
    for h,q in anchor.items():
        v=q['vars'];px=q['renderedPixels']
        assert_(min(dist(px['shell'],rgb(v[k])) for k in ('--theme-bg','--theme-glow','--theme-edge'))<70,f'{h} rendered shell color does not match theme {px}')
        assert_(min(dist(px['paper'],rgb(v[k])) for k in ('--day-paper','--theme-paper-glow'))<35,f'{h} rendered paper color does not match theme {px}')
    assert_(max(anchor[22]['renderedPixels']['paper'])<110,'visible night paper light or underlying white flash')

def rendered_pixels(path,q):
    with Image.open(path) as im:
        im=im.convert('RGB')
        p=q['rects']['paper'];x=int(p['x']+12);y=int(p['y']+12)
        assert_(0<=x<im.width-6 and 0<=y<im.height-6,'paper sampling outside visible screenshot')
        sample=lambda px,py:ImageStat.Stat(im.crop((px,py,px+6,py+6))).median
        shell=[sample(3,3),sample(im.width-10,3),sample(3,im.height-10)]
        ys=[y,int(p['y']+p['height']*.52),int(p['y']+p['height']*.85)]
        paper=[sample(x,py) for py in ys if 0<=py<im.height-6]
        return {'shell':shell[0],'paper':paper[0],'shellSamples':shell,'paperSamples':paper}

def verify_rendered_contrast(q,rec):
    roles={'.chapter-body h2':'paperSamples','.chapter-lede':'paperSamples','.current-time':'paperSamples','.range-label':'paperSamples','.wordmark':'shellSamples','.header-center':'shellSamples'}
    measurements=[]
    for t in q['tests']:
        if t['selector'] not in roles or t['style']!='color':continue
        # Actual glyph foreground style vs screenshot margin swatches; these
        # constrain the visible material layer near upper/mid/lower text.
        px=q['renderedPixels'][roles[t['selector']]]
        minimum=min(contrast(t['fg'],p) for p in px)
        measurements.append({'selector':t['selector'],'min':minimum})
        if minimum<4.42:rec['issues'].append(f"{q['tag']}: visible pixel contrast {t['selector']} {minimum:.3f} < 4.42 (AA 4.5 with raster rounding allowance)")
    q['renderedPixelContrast']=measurements

def modal_check(page,rec,out,label,h):
    click(page,'open-import');d=wait(page,'import-dialog');wait(page,'import-text')
    assert_sample(page,rec,f'{h} listening modal',True)
    click(page,'mode-playlist')
    assert_sample(page,rec,f'{h} playlist modal empty',True)
    wait(page,'playlist-link').fill('https://example.invalid/playlist?id=1')
    expect(d).to_contain_text('无法识别这个网易云歌单链接')
    wait(page,'import-text').fill('invalid')
    click(page,'confirm-import')
    expect(wait(page,'import-error')).to_be_visible()
    assert_sample(page,rec,f'{h} playlist modal error',True)
    capture(page,rec,out,f'{label}-modal-{h:02}',True,False)
    page.get_by_role('button',name='关闭导入窗口').click();expect(d).not_to_be_visible()

def sample_transitions(page,rec):
    # All actual DOM tenth-hours, Vue microtask + real animation frame after
    # each event; compare surface primary color distances / concrete text.
    result=page.evaluate("""async()=>{const e=document.querySelector('.experience'),r=document.querySelector('[data-testid=timeline-range]'),rows=[];for(let i=0;i<240;i++){r.value=String(i/10);r.dispatchEvent(new Event('input',{bubbles:true}));await new Promise(requestAnimationFrame);let s=getComputedStyle(e);rows.push({hour:i/10,scene:e.style.getPropertyValue('--active-hour'),paper:s.getPropertyValue('--day-paper').trim(),paperGlow:s.getPropertyValue('--theme-paper-glow').trim(),bg:s.getPropertyValue('--theme-bg').trim(),glow:s.getPropertyValue('--theme-glow').trim(),edge:s.getPropertyValue('--theme-edge').trim(),ink:getComputedStyle(document.querySelector('.paper h2')).color,clock:getComputedStyle(document.querySelector('.current-time')).color,muted:getComputedStyle(document.querySelector('.range-label')).color,shellInk:getComputedStyle(document.querySelector('.wordmark')).color,active:getComputedStyle(document.querySelector('.hour-mark.active .bar')).backgroundColor,scrollY,sceneY:document.querySelector('.scene-frame').getBoundingClientRect().top});}return rows}""")
    rec['transitionRows']=result
    mx=max(dist(rgb(a['bg']),rgb(b['bg'])) for a,b in zip(result,result[1:]+result[:1]))
    mp=max(dist(rgb(a['paper']),rgb(b['paper'])) for a,b in zip(result,result[1:]+result[:1]))
    rec['maxTenthHourShellDelta']=mx;rec['maxTenthHourPaperDelta']=mp
    assert_(mx<35 and mp<35,f'theme base sudden jump {mx:.1f}/{mp:.1f}')
    # The original scene has intentional fixed anchor holds; verify every
    # actual blend interval contains many intermediate values (not a hard cut).
    intervals=[(4.3,7),(9,12),(14,18),(18,22)]
    rec['blendIntervalCounts']=[{'from':start,'to':end,'shell':len({r['bg'] for r in result if start<=r['hour']<=end}),'paper':len({r['paper'] for r in result if start<=r['hour']<=end})} for start,end in intervals]
    assert_(all(min(i['shell'],i['paper'])>=5 for i in rec['blendIntervalCounts']),'a scene blend interval had no intermediate colors')
    minima={}
    for role,backgrounds,threshold in [('ink',('paper','paperGlow'),4.5),('clock',('paper','paperGlow'),4.5),('muted',('paper','paperGlow'),4.5),('shellInk',('bg','glow','edge'),4.5),('active',('paper','paperGlow'),3)]:
        values=[(min(contrast(r[role],r[k]) for k in backgrounds),r['hour']) for r in result]; minimum,h=min(values)
        minima[role]={'minRatio':minimum,'hour':h}
        assert_(minimum>=threshold-.025,f'actual fractional {role} contrast {minimum:.3f} at {h} < {threshold}')
    rec['actualTransitionContrastMinima']=minima
    rec['sceneYDrift']=max(r['sceneY'] for r in result)-min(r['sceneY'] for r in result)
    if rec['sceneYDrift']>2:rec['issues'].append(f'scene y drift {rec["sceneYDrift"]}px (scroll position: {min(r["scrollY"] for r in result)}–{max(r["scrollY"] for r in result)})')

def timeline_theme(page,rec,out,label,thorough):
    start_timeline(page)
    anchor={}
    hours=list(range(24)) if thorough else list(ANCHORS)+[0,20,23]
    for h in hours:
        raw_hour(page,h)
        q=assert_sample(page,rec,str(h))
        if h in ANCHORS:
            verify_hour(page,h);anchor[h]=q
            capture(page,rec,out,f'{label}-anchor-{h:02}',True,False)
            q['renderedPixels']=rendered_pixels(rec['shots'][-1],q);verify_rendered_contrast(q,rec)
            # Real keyboard focus, then restore same chosen hour.
            loc=wait(page,'timeline-range');loc.focus();loc.press('ArrowRight');raw_hour(page,h)
            assert_sample(page,rec,f'{h} focus')
    verify_palette(anchor)
    for h in (0.5,5.5,9.5,15.5,19.0,19.5,20.5,21.5,23.9):
        raw_hour(page,h);q=assert_sample(page,rec,f'intermediate {h}')
        if thorough and h in (5.5,19.5,20.5,21.5):
            capture(page,rec,out,f'{label}-step-{h}',True,False)
            q['renderedPixels']=rendered_pixels(rec['shots'][-1],q);verify_rendered_contrast(q,rec)
    if thorough: sample_transitions(page,rec)
    set_range(page,'timeline-range',23);verify_hour(page,23);q23=info(page)
    click(page,'next-hour');verify_hour(page,0);q0=info(page)
    assert_(dist(rgb(q23['vars']['--theme-bg']),rgb(q0['vars']['--theme-bg']))<20,'midnight jump')
    click(page,'prev-hour');verify_hour(page,23)
    if thorough:
        for h in ANCHORS:
            raw_hour(page,h);modal_check(page,rec,out,label,h)
    else:
        raw_hour(page,22);modal_check(page,rec,out,label,22)
    # Reduced motion must not freeze palette; scene animation remains disabled.
    click(page,'motion-toggle');expect(wait(page,'motion-toggle')).to_have_attribute('aria-pressed','true')
    for h in ANCHORS:
        raw_hour(page,h);assert_sample(page,rec,f'{h} reduced motion')
        expect(page.locator('.window-scene')).to_have_attribute('data-motion-active','false')
    # Geometry independent of visual theme; compare same chapter anchor widths.
    for key in ('scene','paper','bars','slider'):
        widths=[q['rects'][key]['width'] for q in anchor.values()]
        assert_(max(widths)-min(widths)<=1.5,f'{key} width shift {widths}')
    rec['anchorThemes']={str(h):q['vars'] for h,q in anchor.items()}

def postcard_theme(page,rec,out,label):
    start_timeline(page)
    # Deliberately browse dusk; memory is independently selected.
    raw_hour(page,18);verify_hour(page,18);browsing=info(page)['vars']['--day-paper']
    next_(page,4);next_(page,5)
    selected=wait(page,'memory-song');selected.select_option(index=1)
    rec['chosenSong']=selected.locator('option:checked').inner_text()
    note='把最喜欢的时刻，写进这张明信片。';wait(page,'memory-note').fill(note)
    records=[]
    for h in ANCHORS:
        set_range(page,'memory-range',h);verify_hour(page,h,'memory-hour');q=assert_sample(page,rec,f'memory {h}')
        click(page,'generate-postcard');chapter(page,6);verify_hour(page,h,'scene-clock') if page.get_by_test_id('scene-clock').count() else None
        q2=assert_sample(page,rec,f'card {h}')
        assert_(q2['sceneHour']==f'{h:.3f}',f'card scene hour {q2["sceneHour"]} != selected {h}')
        assert_(q2['vars']['--day-paper']==q['vars']['--day-paper'],'postcard screen theme changed from memory')
        path=postcard(page,out,f'{label}-{h:02}')
        with Image.open(path) as im:
            im=im.convert('RGB');margin=im.getpixel((1060,1420));top=im.getpixel((8,8))
            expected=rgb(q['vars']['--day-paper'])
            assert_(dist(margin,expected)<9,f'actual postcard margin {margin} does not match memory paper {expected}')
            assert_(dist(top,rgb(q['vars']['--theme-paper-glow']))<9,f'actual postcard glow wrong {top}')
        records.append({'hour':h,'path':path,'margin':margin,'top':top,'paper':q['vars']['--day-paper'],'browsingPaper':browsing})
        capture(page,rec,out,f'{label}-card-{h:02}',True,False)
        page.get_by_role('button',name='重新选择时间').click();chapter(page,5)
        expect(wait(page,'memory-note')).to_have_value(note)
        assert_(wait(page,'memory-song').locator('option:checked').inner_text()==rec['chosenSong'],'selected song lost after return')
    assert_(len({tuple(r['margin']) for r in records})==4,'postcard palettes not distinct')
    assert_(records[-1]['paper']!=browsing,'night memory still dusk browsing colors')
    rec['postcardThemes']=records

def dark_data_theme(page,rec,out,label):
    start_timeline(page);raw_hour(page,22);verify_hour(page,22)
    click(page,'open-import');d=wait(page,'import-dialog');click(page,'mode-listening')
    wait(page,'import-year').fill('2025');wait(page,'import-timezone').select_option('480')
    page.get_by_test_id('import-file').set_input_files(str(FIX/'listens-boundary.json'))
    expect(wait(page,'import-preview')).to_contain_text('无效 3 条')
    assert_sample(page,rec,'night listening preview',True)
    click(page,'confirm-import');chapter(page,1)
    expect(wait(page,'days')).to_have_text('5');expect(wait(page,'track-count')).to_have_text('3');expect(wait(page,'artist-count')).to_have_text('2')
    next_(page,2);expect(chapter(page,2)).to_contain_text('并列最多的时段')
    next_(page,3);click(page,'hour-0');verify_hour(page,0)
    heights=page.locator('.hour-mark .bar').evaluate_all('(e)=>e.map(x=>x.getBoundingClientRect().height)')
    rec['independentBarHeights']=heights
    assert_(heights[0]>10 and abs(heights[0]-heights[23])<.5,'equal independent fixture peaks chart height mismatch')
    assert_(max(heights[1:23])<.5,'zero-hour chart invented positive activity')
    assert_sample(page,rec,'real-data dark timeline')
    capture(page,rec,out,label+'-dark-chart',True,False)
    click(page,'open-import');d=wait(page,'import-dialog');click(page,'mode-playlist')
    wait(page,'playlist-link').fill('https://music.163.com/playlist?id=123456789')
    wait(page,'expected-count').fill('5');page.get_by_test_id('import-file').set_input_files(str(FIX/'playlist-partial.json'))
    expect(wait(page,'import-preview')).to_contain_text('缺 2 首')
    click(page,'confirm-import');expect(wait(page,'import-error')).to_contain_text('尚未确认')
    assert_sample(page,rec,'night partial playlist consent',True)
    capture(page,rec,out,label+'-partial',True,False)
    wait(page,'accept-incomplete').check();click(page,'confirm-import');chapter(page,1)
    expect(wait(page,'source-badge')).to_contain_text('我的收藏歌单')
    expect(wait(page,'playlist-track-count')).to_have_text('3')
    expect(wait(page,'playlist-coverage')).to_contain_text('缺 2 首')
    expect(chapter(page,1)).to_contain_text('不是年度听歌时长')

def perf_probe(page,rec,out,label):
    start_timeline(page)
    rec['rapidThemeRAF']=page.evaluate('''async()=>{const range=document.querySelector('[data-testid=timeline-range]'),vals=[];let start,last,n=0;await new Promise(done=>{function frame(ts){if(start===undefined)start=ts;if(last!==undefined)vals.push(ts-last);last=ts;n++;range.value=String((n%240)/10);range.dispatchEvent(new Event('input',{bubbles:true}));if(ts-start<3000)requestAnimationFrame(frame);else done();}requestAnimationFrame(frame);});vals.sort((a,b)=>a-b);return {frames:n,duration:last-start,fps:(n-1)*1000/(last-start),p95:vals[Math.floor(vals.length*.95)],max:vals[vals.length-1]}}''')
    raw_hour(page,22);verify_hour(page,22);capture(page,rec,out,label+'-end',True,False)

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--dist',default=str(ROOT/'dist'));ap.add_argument('--output',required=True);ap.add_argument('--only',default='')
    args=ap.parse_args();out=pathlib.Path(args.output);out.mkdir(parents=True,exist_ok=True)
    cases=[('theme-desktop',(1440,960),partial(timeline_theme,thorough=True)),('theme-390',(390,844),partial(timeline_theme,thorough=False)),('theme-320',(320,720),partial(timeline_theme,thorough=False)),('postcard-themes',(390,844),postcard_theme),('dark-data-theme',(390,844),dark_data_theme),('perf-desktop',(1440,960),perf_probe),('perf-mobile',(390,844),perf_probe)]
    results=[]
    with serve(pathlib.Path(args.dist).resolve()) as base,sync_playwright() as p:
        browser=p.chromium.launch(headless=True,executable_path=os.environ.get('CHROMIUM_PATH'),args=ARGS)
        for label,v,fn in cases:
            if args.only and label not in args.only.split(','):continue
            results.append(run(browser,base,out,label,v,fn))
        browser.close()
    (out/'theme-results.json').write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf8')
    bad=[r['label'] for r in results if not r['completed'] or any(r[k] for k in ['issues','pageerrors','consoleErrors','badResponses','external','requestFailures'])]
    print('FAILURES:',bad);return int(bool(bad))

if __name__=='__main__':raise SystemExit(main())
