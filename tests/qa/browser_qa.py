"""Independent production-build QA, real isolated local Chromium.
python tests/qa/browser_qa.py --output ../qa-music-evidence
No external services/credentials/production writes.
"""
from __future__ import annotations
import argparse, hashlib, json, os, pathlib, re, sys, threading
from contextlib import contextmanager
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright, expect
from PIL import Image

ROOT=pathlib.Path(__file__).resolve().parents[2]
FIX=pathlib.Path(__file__).resolve().parent/"fixtures"
FALLBACK=ROOT.parent/"qa-independent-v03/browser-tmp/chromium"
WIDTHS=[(320,720),(375,812),(390,844),(430,932),(1440,900)]
ARGS=["--no-sandbox","--disable-background-networking","--disable-component-update","--disable-sync","--no-first-run","--no-pings","--proxy-server=http://127.0.0.1:1","--proxy-bypass-list=127.0.0.1","--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1"]

class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*a):pass

@contextmanager
def serve(dist,mount=""):
    prefix=mount.strip("/")
    class Scoped(Quiet):
        def do_GET(self):
            if prefix:
                expected="/"+prefix+"/"
                if not self.path.startswith(expected):
                    self.send_error(404);return
                self.path="/"+self.path[len(expected):]
            super().do_GET()
    server=ThreadingHTTPServer(("127.0.0.1",0),partial(Scoped,directory=str(dist)))
    thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
    try:yield f"http://127.0.0.1:{server.server_port}/"+(prefix+"/" if prefix else "")
    finally:server.shutdown();server.server_close();thread.join(timeout=2)

def assert_(condition,message):
    if not condition:raise AssertionError(message)

def wait(page,id):
    loc=page.get_by_test_id(id)
    expect(loc).to_be_visible(timeout=10000)
    return loc

def chapter(page,n):
    loc=page.locator(f"[data-testid=chapter][data-step='{n}']")
    expect(loc).to_be_visible(timeout=10000)
    return loc

def click(page,id):
    loc=wait(page,id);expect(loc).to_be_enabled(timeout=10000);loc.click();return loc

def next_(page,n):
    click(page,'nav-next');chapter(page,n)

def set_range(page,id,n):
    loc=wait(page,id)
    if n==0:loc.focus();loc.press("Home")
    elif n==23:loc.focus();loc.press("End")
    else:loc.evaluate("(el,n)=>{el.value=String(n);el.dispatchEvent(new Event('input',{bubbles:true}));el.dispatchEvent(new Event('change',{bubbles:true}));}",n)
    expect(loc).to_have_value(str(n));return loc

def wait_visual_settled(page):
    root=page.get_by_test_id('experience')
    if root.get_attribute('data-visual-pending') is not None:
        expect(root).to_have_attribute('data-visual-pending','false',timeout=4000)
        expect(root).to_have_attribute('data-theme-transitioning','false',timeout=4000)
        scene=page.locator('.window-scene')
        if scene.get_attribute('data-scene-transitioning') is not None:
            # New bounded fades intentionally suspend offscreen scene rendering
            # (IntersectionObserver). A full-page evidence screenshot must
            # still depict the exact target, so prove real resume first; do not
            # loosen the 4s gate for a scene that is already visible.
            geom=lambda:scene.evaluate("(e)=>{const r=e.getBoundingClientRect();return {x:r.x,y:r.y,right:r.right,bottom:r.bottom,viewport:[innerWidth,innerHeight],scrollY,visibleArea:Math.max(0,Math.min(r.right,innerWidth)-Math.max(r.x,0))*Math.max(0,Math.min(r.bottom,innerHeight)-Math.max(r.y,0))}}")
            before=geom()
            if scene.get_attribute('data-scene-transitioning')=='true' and before['visibleArea']==0:
                target=scene.get_attribute('data-scene-hour')
                canvas=page.locator('.scene-canvas')
                before_hash=hashlib.sha256(canvas.evaluate('(c)=>c.toDataURL()').encode()).hexdigest()[:20]
                scene.scroll_into_view_if_needed()
                expect(scene).to_have_attribute('data-scene-transitioning','false',timeout=4000)
                after=geom()
                assert_(after['visibleArea']>0,'offscreen scene never returned into view')
                expect(scene).to_have_attribute('data-scene-hour',target)
                after_hash=hashlib.sha256(canvas.evaluate('(c)=>c.toDataURL()').encode()).hexdigest()[:20]
                event={'before':before,'after':after,'targetHour':target,'beforeCanvasSHA':before_hash,'settledCanvasSHA':after_hash,'settled':True}
                page.evaluate("(e)=>{(window.__qaOffscreenPauses??=[]).push(e);window.scrollTo({top:e.before.scrollY,behavior:'instant'})}",event)
            else:
                expect(scene).to_have_attribute('data-scene-transitioning','false',timeout=4000)

def verify_hour(page,n,id='current-hour'):
    # Data readout updates immediately. Since v1.1.1 the large scene/material
    # deliberately commits after gesture release and one contrast-safe fade.
    expect(wait(page,id)).to_contain_text(f"{n:02}:00")
    wait_visual_settled(page)
    expect(page.locator('.scene-clock')).to_have_text(f"{n:02}:00",timeout=4000)

def snap(page,out,label,full=True):
    # Wait for actual images/fades; not replacement with placeholders.
    page.wait_for_timeout(500)
    wait_visual_settled(page)
    path=out/f"{label}.png";page.screenshot(path=str(path),full_page=full)
    return str(path)

def layout(page,rec,label):
    v=page.evaluate("""() => ({
      viewport:innerWidth, doc:document.documentElement.scrollWidth,
      body:document.body.scrollWidth,
      outside:[...document.querySelectorAll('button,input,textarea,select,a')].map(e=>({text:(e.innerText||e.getAttribute('aria-label')||'').slice(0,40),id:e.getAttribute('data-testid'),r:e.getBoundingClientRect().toJSON(),display:getComputedStyle(e).display,visible:getComputedStyle(e).visibility})).filter(x=>x.r.width>0&&x.r.height>0&&x.display!=='none'&&x.visible!=='hidden'&&(x.r.x<-2||x.r.right>innerWidth+2)).slice(0,12)
    })""")
    rec["layouts"].append({"at":label,**v})
    if max(v["doc"],v["body"])>v["viewport"]+2:rec["issues"].append(f"horizontal overflow {label}: {v}")
    if v["outside"]:rec["issues"].append(f"controls outside viewport {label}: {v['outside']}")

def capture(page,rec,out,label,shot=True,full=True):
    page.wait_for_timeout(250)
    layout(page,rec,label)
    if shot:rec["shots"].append(snap(page,out,label,full))

def install_observers(ctx,page,base,rec):
    def route(r):
        u=urlsplit(r.request.url)
        if u.scheme in ("data","blob","about") or (u.hostname=="127.0.0.1" and u.port==urlsplit(base).port):r.continue_()
        else:rec["external"].append(r.request.url);r.abort()
    ctx.route("**/*",route)
    page.on("pageerror",lambda e:rec["pageerrors"].append(str(e)))
    page.on("console",lambda m:rec["consoleErrors"].append(m.text) if m.type=="error" else None)
    page.on("response",lambda r:rec["badResponses"].append([r.status,r.url]) if r.status>=400 else None)
    page.on("requestfailed",lambda r:rec["requestFailures"].append([r.failure,r.url]))

def postcard(page,out,label):
    img=wait(page,'postcard-image');expect(img).to_be_visible(timeout=15000)
    save=wait(page,'save-postcard');expect(save).to_be_enabled(timeout=15000)
    with page.expect_download(timeout=10000) as download:save.click()
    path=out/f"{label}-download.png";download.value.save_as(str(path))
    with Image.open(path) as im:
        assert_(im.format=="PNG" and im.size==(1080,1440),f"postcard wrong format/dimensions {im.format} {im.size}")
        thumb=im.convert("RGB").resize((32,32)); assert_(len(set(thumb.get_flattened_data() if hasattr(thumb,"get_flattened_data") else thumb.getdata()))>10,"postcard blank")
    return str(path)

def timeline(page,rec,out,label,thorough):
    scene=page.locator('.window-scene')
    expect(scene).to_have_attribute('data-scene-ready','true',timeout=15000)
    expect(scene).to_have_attribute('data-scene-fallback','false')
    set_range(page,'timeline-range',23);verify_hour(page,23)
    click(page,'next-hour');verify_hour(page,0)
    click(page,'prev-hour');verify_hour(page,23)
    # v1.2 bounded native slider: the endpoint never wraps. Explicit
    # previous/next-hour buttons above still implement cyclic navigation.
    wait(page,'timeline-range').focus();wait(page,'timeline-range').press('ArrowRight');verify_hour(page,23)
    # Actual tap buttons, not hypothetical interaction.
    click(page,'hour-7');verify_hour(page,7)
    # Ensure visible scene reacts while range is revealed. Capture viewport, not fullpage only.
    range_=wait(page,'timeline-range');range_.scroll_into_view_if_needed()
    page.wait_for_timeout(500)
    bounds=page.evaluate("""() => {let range=document.querySelector('[data-testid=timeline-range]').getBoundingClientRect();let frame=document.querySelector('.scene-frame').getBoundingClientRect();return {viewport:innerHeight,range:{top:range.top,bottom:range.bottom},scene:{top:frame.top,bottom:frame.bottom,visible:Math.max(0,Math.min(frame.bottom,innerHeight)-Math.max(frame.top,0))}}}""")
    rec["timelineSceneVisibility"]=bounds
    rec["shots"].append(snap(page,out,label+"-active-slider",False))
    if bounds["scene"]["visible"]<100:rec["issues"].append("timeline core UX: scene visible height <100px when slider shown")
    # Genuine pointer drag. Canvas/scene should follow; release snaps to integer.
    box=range_.bounding_box();assert_(box,"slider has no bbox")
    y=box["y"]+box["height"]/2
    page.mouse.move(box["x"]+box["width"]*.3,y);page.mouse.down();page.mouse.move(box["x"]+box["width"]*.74,y,steps=12);page.mouse.up();page.wait_for_timeout(250)
    n=float(range_.input_value());assert_(0<=n<=23 and n==round(n),"range failed to snap")
    verify_hour(page,int(n))
    # Real touchscreen drag through CDP, in the mobile emulated context, not a
    # physical Android/iOS device test. Verify the native control value changes.
    if page.viewport_size['width']<500:
        range_.scroll_into_view_if_needed()
        box=range_.bounding_box();assert_(box,'touch slider has no bbox')
        cdp=page.context.new_cdp_session(page)
        start=box['x']+box['width']*.15;end=box['x']+box['width']*.90;y=box['y']+box['height']/2
        cdp.send('Input.dispatchTouchEvent',{'type':'touchStart','touchPoints':[{'x':start,'y':y,'id':0}]})
        for i in range(1,11):
            cdp.send('Input.dispatchTouchEvent',{'type':'touchMove','touchPoints':[{'x':start+(end-start)*i/10,'y':y,'id':0}]})
        cdp.send('Input.dispatchTouchEvent',{'type':'touchEnd','touchPoints':[]})
        page.wait_for_timeout(200);cdp.detach()
        h=float(range_.input_value());rec['touchRangeResult']=h
        assert_(h>=18 and h==round(h),'touchscreen slider drag did not reach late day')
        verify_hour(page,int(h))
    if thorough:
        rec['sceneHashes']={}
        for hour in (7,10,12,16,18,20,22):
            click(page,f"hour-{hour}");verify_hour(page,hour);page.wait_for_timeout(1000)
            expect(scene).to_have_attribute('data-scene-hour',f'{hour:.3f}')
            img=page.locator('.scene-canvas').evaluate('(c)=>c.toDataURL()')
            rec['sceneHashes'][str(hour)]=hashlib.sha256(img.encode()).hexdigest()[:20]
            rec["shots"].append(snap(page,out,f"{label}-scene-{hour:02}",True))
        assert_(len(set(rec['sceneHashes'].values()))>=5,'scene canvas stayed static across hours')
        rec["fps"]=page.evaluate("""async()=>{let n=0,first,last;const values=[];let r=document.querySelector('[data-testid=timeline-range]');await new Promise(resolve=>{function step(ts){if(first===undefined)first=ts;if(last!==undefined)values.push(ts-last);last=ts;n++;r.value=String((n%240)/10);r.dispatchEvent(new Event('input',{bubbles:true}));if(ts-first<2000)requestAnimationFrame(step);else resolve()}requestAnimationFrame(step)});values.sort((a,b)=>a-b);return {frames:n,ms:last-first,fps:(n-1)*1000/(last-first),p95:values[Math.floor(values.length*.95)]}}""")
        # Reset to a canonical hour after synthetic workload.
        click(page,'hour-18');verify_hour(page,18)

def full_demo(page,rec,out,label,thorough):
    chapter(page,0);capture(page,rec,out,label+"-01")
    rec["introCTA"]=page.evaluate("""()=>{const els=[document.querySelector('[data-testid=start-demo]'),document.querySelector('.scene-open-button')].filter(Boolean);return {viewport:innerHeight,actions:els.map(el=>{const r=el.getBoundingClientRect();return {text:el.innerText,top:r.top,bottom:r.bottom,visible:Math.max(0,Math.min(r.bottom,innerHeight)-Math.max(r.top,0))}})}}""")
    if page.locator('.scene-open-button').count():
        assert_(any(x['visible']>=36 for x in rec['introCTA']['actions']),"no usable start action in opening viewport")
    expect(wait(page,'source-badge')).to_contain_text('模拟数据')
    expect(wait(page,'sound-toggle')).to_have_attribute('aria-pressed','false')
    if page.viewport_size['width']==390 and page.locator('.scene-open-button').count():page.locator('.scene-open-button').tap()
    else:click(page,'start-demo')
    chapter(page,1)
    expect(wait(page,'source-badge')).to_contain_text('模拟数据')
    expect(wait(page,'total-duration')).to_be_visible()
    capture(page,rec,out,label+"-02",thorough)
    next_(page,2);capture(page,rec,out,label+"-03",thorough)
    next_(page,3);capture(page,rec,out,label+"-04")
    timeline(page,rec,out,label,thorough)
    next_(page,4);capture(page,rec,out,label+"-05",thorough)
    track=wait(page,'featured-track').inner_text();page.get_by_role('button',name='下一首').click()
    assert_(wait(page,'featured-track').inner_text()!=track,"record navigation did not change track")
    next_(page,5);capture(page,rec,out,label+"-06")
    set_range(page,'memory-range',7);verify_hour(page,7,'memory-hour')
    note=wait(page,'memory-note');note.fill("记忆🌇"+"海"*40)
    visible_len=page.evaluate("(s)=>[...new Intl.Segmenter('zh-CN',{granularity:'grapheme'}).segment(s)].length",note.input_value())
    assert_(visible_len==40,f"note length {visible_len}, expected clipped 40 graphemes")
    note.fill("给明天的我，留一扇窗。")
    # Explicit track selection ensures postcard content can be checked visually.
    select=wait(page,'memory-song');select.select_option(index=1)
    rec["selectedSong"]=select.locator("option:checked").inner_text()
    click(page,'generate-postcard');chapter(page,6)
    rec["postcard"]=postcard(page,out,label)
    capture(page,rec,out,label+"-07")
    click(page,'share-page');expect(page.get_by_text(re.compile('链接|本机预览')).last).to_be_visible()
    # Memory back button should restore chosen hour, note and track.
    page.get_by_role("button",name="重新选择时间").click();chapter(page,5)
    verify_hour(page,7,'memory-hour');expect(wait(page,'memory-note')).to_have_value("给明天的我，留一扇窗。")

def open_import(page):
    click(page,'open-import');d=wait(page,'import-dialog');expect(d).to_have_attribute('open','');return d

def listening_import(page,rec,out,label,file):
    d=open_import(page);click(page,'mode-listening');wait(page,'import-year').fill('2025');wait(page,'import-timezone').select_option('480')
    page.get_by_test_id('import-file').set_input_files(str(FIX/'listens-malformed.json'))
    expect(wait(page,'import-error')).to_be_visible()
    capture(page,rec,out,label+'-invalid')
    page.get_by_test_id('import-file').set_input_files(str(file))
    expect(wait(page,'import-preview')).to_contain_text('无效 3 条')
    expect(wait(page,'import-preview')).to_contain_text('重复 1 条')
    click(page,'confirm-import');chapter(page,1)
    expect(wait(page,'source-badge')).to_contain_text('我的播放记录')
    expect(wait(page,'days')).to_have_text('5');expect(wait(page,'track-count')).to_have_text('3');expect(wait(page,'artist-count')).to_have_text('2')
    expect(wait(page,'total-duration')).to_contain_text('4');expect(wait(page,'total-duration')).to_contain_text('分钟')
    expect(chapter(page,1)).to_contain_text('4 分 00 秒')
    capture(page,rec,out,label+'-stats')
    next_(page,2)
    expect(chapter(page,2)).to_contain_text('并列最多的时段')
    expect(chapter(page,2)).to_contain_text('00:00')
    expect(chapter(page,2)).to_contain_text('23:00')
    capture(page,rec,out,label+'-tie')
    next_(page,3)
    click(page,'hour-1');expect(chapter(page,3)).to_contain_text('没有播放记录')
    click(page,'hour-23');expect(chapter(page,3)).to_contain_text('2 分 00 秒')
    next_(page,4);next_(page,5)
    set_range(page,'memory-range',12);verify_hour(page,12,'memory-hour')
    expect(chapter(page,5)).to_contain_text('00:00、23:00')
    wait(page,'memory-note').fill('这是我的独立纪念时刻')
    click(page,'generate-postcard');chapter(page,6);rec["postcard"]=postcard(page,out,label);capture(page,rec,out,label+'-card')

def playlist_import(page,rec,out,label):
    d=open_import(page);click(page,'mode-playlist')
    wait(page,'playlist-link').fill('https://music.163.com/playlist?id=123456789&utm_source=QA')
    expect(d).to_contain_text('已识别歌单 ID 123456789')
    expect(d).to_contain_text('不直连平台获取歌曲')
    # No file => error (never claim full data)
    click(page,'confirm-import');expect(wait(page,'import-error')).to_be_visible()
    wait(page,'expected-count').fill('5');page.get_by_test_id('import-file').set_input_files(str(FIX/'playlist-partial.json'))
    expect(wait(page,'import-preview')).to_contain_text('已导入 3 首')
    expect(wait(page,'import-preview')).to_contain_text('缺 2 首')
    click(page,'confirm-import');expect(wait(page,'import-error')).to_contain_text('尚未确认')
    expect(d).to_be_visible()
    capture(page,rec,out,label+'-partial')
    wait(page,'accept-incomplete').check();click(page,'confirm-import');chapter(page,1)
    expect(wait(page,'source-badge')).to_contain_text('我的收藏歌单')
    expect(wait(page,'playlist-track-count')).to_have_text('3');expect(wait(page,'playlist-coverage')).to_contain_text('缺 2 首')
    expect(chapter(page,1)).to_contain_text('不是年度听歌时长')
    capture(page,rec,out,label+'-stats')
    next_(page,2);expect(chapter(page,2)).to_contain_text('不推断听歌钟点')
    next_(page,3)
    click(page,'hour-7');wait(page,'assign-song').select_option('A');click(page,'assign-confirm');expect(chapter(page,3)).to_contain_text('你在 07:00 放下了')
    click(page,'hour-12');expect(chapter(page,3)).to_contain_text('此刻未安放歌曲')
    click(page,'hour-7');expect(chapter(page,3)).to_contain_text('你在 07:00 放下了')
    capture(page,rec,out,label+'-assignment')
    next_(page,4);next_(page,5)
    set_range(page,'memory-range',7);wait(page,'memory-note').fill('收藏时刻不是播放历史')
    click(page,'generate-postcard');chapter(page,6);rec["postcard"]=postcard(page,out,label);capture(page,rec,out,label+'-card')

def same_count_mismatch(page,rec,out,label):
    d=open_import(page);click(page,'mode-playlist')
    obj=json.loads((FIX/'playlist-partial.json').read_text())
    obj['expectedCount']=3
    obj['expected_track_ids']=['A','B','X']
    wait(page,'import-text').fill(json.dumps(obj,ensure_ascii=False));page.get_by_role('button',name='核对数据').click()
    expect(wait(page,'import-preview')).to_contain_text('已导入 3 首')
    click(page,'confirm-import')
    # Incorrect same-count source should stay in dialog, never bypass explicit consent.
    assert_(d.is_visible(),"same-count mismatched playlist expected IDs bypassed consent")
    expect(wait(page,'import-error')).to_contain_text('尚未确认');capture(page,rec,out,label+'-mismatch')

def empty_and_templates(page,rec,out,label):
    d=open_import(page)
    # Verify the four downloadable local data templates really exist and parse.
    import csv
    rec['templates']=[]
    for mode in ('listening','playlist'):
        click(page,'mode-'+mode)
        for fmt in ('CSV','JSON'):
            with page.expect_download(timeout=10000) as ev:
                d.get_by_role('button',name=re.compile('下载 '+fmt+' 模板')).click()
            dl=ev.value;path=out/(mode+'-'+fmt.lower()+'-template.'+fmt.lower());dl.save_as(str(path))
            content=path.read_text(encoding='utf-8-sig')
            if fmt=='JSON':
                obj=json.loads(content);assert_(bool(obj),'empty JSON template')
            else:
                rows=list(csv.reader(content.splitlines()));assert_(len(rows)>=2,'empty CSV template')
            rec['templates'].append(dl.suggested_filename)
    click(page,'mode-listening');wait(page,'import-year').fill('2024')
    page.get_by_test_id('import-file').set_input_files(str(FIX/'listens-zero.json'))
    expect(wait(page,'import-preview')).to_contain_text('有效记录')
    click(page,'confirm-import');chapter(page,1)
    expect(wait(page,'days')).to_have_text('0')
    expect(wait(page,'track-count')).to_have_text('0')
    expect(chapter(page,1)).to_contain_text('本年度没有有效播放时长')
    capture(page,rec,out,label+'-zero')
    next_(page,2);expect(chapter(page,2)).to_contain_text('没有高峰时段')
    assert_(page.get_by_test_id('peak-hour').count()==0,'zero duration fabricated a peak')
    next_(page,3);expect(chapter(page,3)).to_contain_text('没有播放记录')
    assert_('365天' not in chapter(page,3).inner_text(),'leap year incorrectly described as 365 days')
    next_(page,4);next_(page,5)
    set_range(page,'memory-range',18);click(page,'generate-postcard');chapter(page,6)
    rec['postcard']=postcard(page,out,label)
    capture(page,rec,out,label+'-card')

def audio_and_motion(page,rec,out,label):
    chapter(page,0);expect(wait(page,'sound-toggle')).to_have_attribute('aria-pressed','false')
    m0=page.evaluate("window.__qaAudio?.created??-1");assert_(m0==0,f"Web Audio context created before opt-in ({m0})")
    click(page,'sound-toggle');expect(wait(page,'sound-toggle')).to_have_attribute('aria-pressed','true');page.wait_for_timeout(750)
    rec["audioEnabled"]=page.evaluate("({created:window.__qaAudio.created,states:window.__qaAudio.contexts.map(c=>c.state)})")
    assert_(rec["audioEnabled"]["created"]==1,"opt-in should own one context")
    # Measure real WebAudio master-node time-domain output; probe does not route
    # additional audio to output, record only RMS/peak, no subjective listening claim.
    rec['audioOutput']=page.evaluate("""async()=>{const an=window.__qaAudio.analyser;if(!an)return null;let maxPeak=0,maxRms=0,samples=0;const x=new Float32Array(an.fftSize);for(let i=0;i<12;i++){an.getFloatTimeDomainData(x);let sum=0;for(const v of x){maxPeak=Math.max(maxPeak,Math.abs(v));sum+=v*v}maxRms=Math.max(maxRms,Math.sqrt(sum/x.length));samples+=x.length;await new Promise(r=>setTimeout(r,50))}return {maxPeak,maxRms,samples}}""")
    assert_(rec['audioOutput'] and 0.00001<rec['audioOutput']['maxRms'] and rec['audioOutput']['maxPeak']<1, "audio opt-in not audibly nonzero or clips")
    click(page,'start-demo');chapter(page,1);next_(page,2);next_(page,3)
    for n in [2,6,12,18,23,0,7,22,3,18]:click(page,f"hour-{n}")
    rec["audioScrub"]=page.evaluate("({created:window.__qaAudio.created,active:window.__qaAudio.active,max:window.__qaAudio.max,states:window.__qaAudio.contexts.map(c=>c.state),starts:window.__qaAudio.starts})")
    assert_(rec["audioScrub"]["created"]==1,"rapid scrub created multiple contexts")
    assert_(rec["audioScrub"]["active"]<=6 and rec["audioScrub"]["max"]<=7,"audio sources accumulated during scrub (allow transient ended event dispatch)")
    # Simulate page visibility event deterministically; actual headless tab focus
    # is not a mobile physical device visibility test.
    page.evaluate("""() => {Object.defineProperty(document,'hidden',{configurable:true,value:true});document.dispatchEvent(new Event('visibilitychange'));}""")
    page.wait_for_timeout(800)
    rec["audioHidden"]=page.evaluate("window.__qaAudio.contexts.map(c=>c.state)")
    rec["sceneStatusHidden"]=page.locator('.scene-bookmark').inner_text()
    assert_("已暂停" in rec["sceneStatusHidden"] or all(s!='running' for s in rec["audioHidden"]),"page visibility did not pause audio")
    page.evaluate("""() => {delete document.hidden;document.dispatchEvent(new Event('visibilitychange'));}""")
    click(page,'sound-toggle');expect(wait(page,'sound-toggle')).to_have_attribute('aria-pressed','false')
    page.wait_for_timeout(250)
    rec["audioMuted"]=page.evaluate("({active:window.__qaAudio.active,states:window.__qaAudio.contexts.map(c=>c.state)})")
    assert_(all(x!='running' for x in rec['audioMuted']['states']),"muting did not suspend audio context")
    expect(wait(page,'motion-toggle')).to_have_attribute('aria-pressed','false')
    click(page,'motion-toggle');expect(wait(page,'motion-toggle')).to_have_attribute('aria-pressed','true')
    expect(page.locator('.window-scene')).to_have_attribute('data-motion-active','false')
    capture(page,rec,out,label+'-motion-reduced')

AUDIO_INIT="""(() => {
  const C=window.AudioContext||window.webkitAudioContext;
  window.__qaAudio={contexts:[],created:0,active:0,max:0,starts:0};
  if(!C)return;
  function instrument(c){
    const m=window.__qaAudio;m.contexts.push(c);m.created++;
    for(const method of ['createOscillator','createBufferSource']){
      const orig=c[method].bind(c);
      c[method]=(...args)=>{let n=orig(...args);let active=false;
        const start=n.start.bind(n);n.start=(...a)=>{if(!active){active=true;m.active++;m.starts++;m.max=Math.max(m.active,m.max)}return start(...a)};
        n.addEventListener('ended',()=>{if(active){m.active--;active=false}});return n;
      }
    }
    return c
  }
  const connect=AudioNode.prototype.connect;
  AudioNode.prototype.connect=function(...args){
    const result=connect.apply(this,args);
    if(args[0]===this.context.destination && !window.__qaAudio.analyser){
      const an=this.context.createAnalyser();an.fftSize=1024;
      connect.call(this,an);window.__qaAudio.analyser=an;
    }
    return result
  };
  const wrapped=new Proxy(C,{construct(target,args){return instrument(Reflect.construct(target,args))}});
  if(window.AudioContext)window.AudioContext=wrapped;else window.webkitAudioContext=wrapped;
})()"""

def run(browser,base,out,label,viewport,fn,audio=False,reduced=False):
    rec={"label":label,"viewport":viewport,"completed":False,"issues":[],"shots":[],"layouts":[],"pageerrors":[],"consoleErrors":[],"badResponses":[],"external":[],"requestFailures":[]}
    ctx=browser.new_context(viewport=dict(width=viewport[0],height=viewport[1]),device_scale_factor=1,is_mobile=viewport[0]<500,has_touch=viewport[0]<500,accept_downloads=True,service_workers="block",reduced_motion='reduce' if reduced else 'no-preference')
    if audio:ctx.add_init_script(AUDIO_INIT)
    p=ctx.new_page();p.set_default_timeout(9000);install_observers(ctx,p,base,rec)
    try:
        p.goto(base,wait_until='load');p.wait_for_timeout(500)
        if reduced:
            expect(wait(p,'motion-toggle')).to_have_attribute('aria-pressed','true')
            expect(p.locator('.window-scene')).to_have_attribute('data-motion-active','false')
        rec["startup"]=p.evaluate("""()=>{const n=performance.getEntriesByType('navigation')[0];return {domContentLoadedMs:Math.round(n.domContentLoadedEventEnd),loadMs:Math.round(n.loadEventEnd),resources:performance.getEntriesByType('resource').length,transferBytes:performance.getEntriesByType('resource').reduce((a,e)=>a+e.transferSize,0),sceneReady:document.querySelector('.window-scene')?.dataset.sceneReady}}""")
        fn(p,rec,out,label);rec["completed"]=True
    except Exception as e:
        rec["issues"].append(str(e))
        try:rec["shots"].append(snap(p,out,label+'-failed'))
        except Exception:pass
    finally:
        try:rec["offscreenPauses"]=p.evaluate("window.__qaOffscreenPauses||[]")
        except Exception:pass
        try:rec["lastText"]=p.locator('body').inner_text()[:2000]
        except Exception:pass
        ctx.close()
    print(label,"completed",rec["completed"],"issues",rec["issues"],flush=True)
    return rec

def intro_smoke(page,rec,out,label):
    chapter(page,0);capture(page,rec,out,label+'-closed')
    expect(page.locator('.window-scene')).to_have_attribute('data-scene-ready','true')
    open_btn=page.locator('.scene-open-button');expect(open_btn).to_be_visible()
    # Verify CSS-backed curtain image has the correct document-relative URL and
    # that the browser actually loaded the image (not an asset-free placeholder).
    rec['curtainResource']=page.evaluate("""()=>performance.getEntriesByType('resource').filter(e=>e.name.includes('window-curtain.webp')).map(e=>({name:e.name,bytes:e.transferSize,responseStatus:e.responseStatus}))""")
    assert_(rec['curtainResource'] and all(x['bytes']>0 for x in rec['curtainResource']),'curtain image not loaded from local production artifact')
    open_btn.tap();chapter(page,1);capture(page,rec,out,label+'-open')
    next_(page,2);next_(page,3)
    click(page,'hour-12');verify_hour(page,12);capture(page,rec,out,label+'-day')

def main():
    args=argparse.ArgumentParser()
    args.add_argument("--dist",default=str(ROOT/'dist'))
    args.add_argument("--output",default=str(ROOT.parent/'qa-music-evidence'))
    args.add_argument("--widths",default='320,375,390,430,1440')
    args.add_argument("--only",default='',help="comma separated label subset")
    args.add_argument('--mount',default='',help='nested local mount path, e.g. project/')
    ns=args.parse_args();dist=pathlib.Path(ns.dist).resolve();assert_((dist/'index.html').is_file(),'dist index absent')
    out=pathlib.Path(ns.output);out.mkdir(parents=True,exist_ok=True)
    records=[]
    with serve(dist,ns.mount) as base,sync_playwright() as p:
        exe=os.environ.get('CHROMIUM_PATH') or (str(FALLBACK) if FALLBACK.exists() else None)
        browser=p.chromium.launch(executable_path=exe,headless=True,args=ARGS)
        cases=[]
        for v in WIDTHS:
            if str(v[0]) in ns.widths.split(','):cases.append((f'demo-{v[0]}',v,partial(full_demo,thorough=v[0] in (390,1440)),False,False))
        cases += [('listen-json',(390,844),partial(listening_import,file=FIX/'listens-boundary.json'),False,False),
                  ('listen-csv',(1440,900),partial(listening_import,file=FIX/'listens-boundary.csv'),False,False),
                  ('playlist-partial',(390,844),playlist_import,False,False),
                  ('playlist-mismatch',(390,844),same_count_mismatch,False,False),
                  ('audio-motion',(390,844),audio_and_motion,True,False),
                  ('empty-templates',(320,720),empty_and_templates,False,False),
                  ('intro-smoke',(390,844),intro_smoke,False,False),
                  ('reduced-motion',(320,720),lambda p,r,o,l: (chapter(p,0),capture(p,r,o,l)),False,True)]
        for label,v,fn,audio,reduced in cases:
            if ns.only and label not in ns.only.split(','):continue
            records.append(run(browser,base,out,label,v,fn,audio,reduced))
        browser.close()
    (out/'browser-results.json').write_text(json.dumps(records,ensure_ascii=False,indent=2),encoding='utf8')
    bad=[r["label"] for r in records if not r["completed"] or r["issues"] or r["pageerrors"] or r["external"] or r["badResponses"] or r["consoleErrors"] or r["requestFailures"]]
    print("FAILURES:",bad)
    return int(bool(bad))

if __name__=='__main__':raise SystemExit(main())
