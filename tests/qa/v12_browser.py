"""Independent real-browser QA for Year in a Day v1.2.
Baseline: frozen v1.1.1 tag, candidate: --dist externally supplied. No product state injection.
All audio/scene images loaded via local static HTTP; private data fabricated for tests.
"""
from __future__ import annotations
import argparse, hashlib, json, os, pathlib, re, time
from functools import partial
from playwright.sync_api import sync_playwright,expect
from PIL import Image
from browser_qa import (ARGS, ROOT, FIX, serve, run, click, wait, next_, chapter,
                        verify_hour, wait_visual_settled, capture, layout, postcard, open_import, assert_)
from comfort_browser_qa import read_state

CHROMIUM_ARGS=ARGS + ['--enable-unsafe-swiftshader','--use-gl=angle','--use-angle=swiftshader','--ignore-gpu-blocklist']

def timeline_start(page):
    click(page,'start-demo');chapter(page,1);next_(page,2);next_(page,3)
    expect(page.locator('.window-scene')).to_have_attribute('data-scene-ready','true',timeout=15000)
    click(page,'hour-18');verify_hour(page,18);page.wait_for_timeout(400)

def settled_capture(page,rec,out,label,full=False):
    page.wait_for_timeout(250);layout(page,rec,label);wait_visual_settled(page)
    out.mkdir(parents=True,exist_ok=True)
    path=out/(label+'.png');page.screenshot(path=str(path),full_page=full,timeout=25000);rec['shots'].append(str(path))

def state(page,slider_id,clock_id):
    root=page.get_by_test_id('experience');slider=page.get_by_test_id(slider_id)
    return {**read_state(page),'sliderValue':slider.input_value(),'min':slider.get_attribute('min'),'max':slider.get_attribute('max'),'step':slider.get_attribute('step'),'sliderAria':slider.get_attribute('aria-valuetext'),'dataClock':page.get_by_test_id(clock_id).inner_text(),'chapter':root.get_attribute('data-chapter')}

def native_end(page,rec,slider_id,clock_id,endpoint,touch=False):
    slider=wait(page,slider_id);page.wait_for_timeout(750);slider.scroll_into_view_if_needed();wait_visual_settled(page);slider.scroll_into_view_if_needed();page.wait_for_timeout(150)
    box=slider.bounding_box();assert_(box,'range has no bbox')
    x0=box['x']+0.45*box['width'];x1=box['x']+(box['width']-1 if endpoint=='right' else 1);y=box['y']+box['height']/2
    before=state(page,slider_id,clock_id)
    samples=[]
    if touch:
        cdp=page.context.new_cdp_session(page)
        cdp.send('Input.dispatchTouchEvent',{'type':'touchStart','touchPoints':[{'x':x0,'y':y,'id':0}]})
        for i in range(1,13):
            x=x0+(x1-x0)*i/12
            cdp.send('Input.dispatchTouchEvent',{'type':'touchMove','touchPoints':[{'x':x,'y':y,'id':0}]})
            if i in (1,6,12):samples.append(state(page,slider_id,clock_id))
        cdp.send('Input.dispatchTouchEvent',{'type':'touchEnd','touchPoints':[]});cdp.detach()
    else:
        page.mouse.move(x0,y);page.mouse.down()
        for i in range(1,13):
            page.mouse.move(x0+(x1-x0)*i/12,y)
            if i in (1,6,12):samples.append(state(page,slider_id,clock_id))
        page.mouse.up()
    page.wait_for_timeout(150);wait_visual_settled(page)
    after=state(page,slider_id,clock_id)
    rec.setdefault('endpoints',[]).append({'slider':slider_id,'endpoint':endpoint,'modality':'touch' if touch else 'mouse','before':before,'samples':samples,'after':after})
    # Large visual scene/theme held during physical scrub, but selection moved.
    assert_(all(q['scrubbing']=='true' for q in samples),'native gesture not captured as active scrub')
    for q in samples:
        assert_((q['sceneHour'],q['paper'],q['shell'])==(before['sceneHour'],before['paper'],before['shell']), 'theme/scene changed while physical range held')
    assert_(after['scrubbing']=='false' and after['themeTransitioning']=='false' and after['sceneTransitioning']=='false','range did not settle after release')
    return after

def verify_endpoint(q,h):
    assert_(float(q['sliderValue'])==h,f'input value {q["sliderValue"]} != {h}')
    assert_(q['sliderAria']==f'{h:02}:00',f'aria {q["sliderAria"]} != {h:02}:00')
    assert_(f'{h:02}:00' in q['dataClock'],f'data clock {q["dataClock"]} != {h:02}:00')
    assert_(q['sceneClock']==f'{h:02}:00' and q['sceneHour']==f'{h:.3f}',f'scene mismatch {q}')

def endpoints_case(page,rec,out,label,baseline=False,touch=False):
    timeline_start(page)
    for slider_id,clock_id in [('timeline-range','current-hour'),('memory-range','memory-hour')]:
        if slider_id=='memory-range':next_(page,4);next_(page,5);page.wait_for_timeout(600)
        q= native_end(page,rec,slider_id,clock_id,'right',touch)
        expected=0 if baseline and slider_id=='timeline-range' else 23
        verify_endpoint(q,expected)
        settled_capture(page,rec,out,label+'-'+slider_id+'-right')
        q=native_end(page,rec,slider_id,clock_id,'left',touch);verify_endpoint(q,0)
        # Home/End selects slider endpoints; arithmetic keys obey a bounded range.
        slider=wait(page,slider_id);slider.focus();slider.press('End');wait_visual_settled(page);q=state(page,slider_id,clock_id);verify_endpoint(q,23)
        slider.press('ArrowRight');wait_visual_settled(page);q=state(page,slider_id,clock_id);verify_endpoint(q,0 if baseline else 23)
        rec.setdefault('keyResults',[]).append({'slider':slider_id,'key':'End+ArrowRight','state':q})
        slider.press('Home');wait_visual_settled(page);q=state(page,slider_id,clock_id);verify_endpoint(q,0)
        slider.press('ArrowLeft');wait_visual_settled(page);q=state(page,slider_id,clock_id);verify_endpoint(q,23 if baseline else 0)
        rec['keyResults'].append({'slider':slider_id,'key':'Home+ArrowLeft','state':q})
        slider.press('End');wait_visual_settled(page)
        # Explicit cyclic arrows remain separate from the bounded range movement.
        click(page,'next-hour' if slider_id=='timeline-range' else 'memory-next-hour');wait_visual_settled(page)
        verify_endpoint(state(page,slider_id,clock_id),0)
        click(page,'prev-hour' if slider_id=='timeline-range' else 'memory-prev-hour');wait_visual_settled(page)
        verify_endpoint(state(page,slider_id,clock_id),23)

# Hand-calculated oracle. A: 40+120+180+10=350 s / 4 unique events,
# B same title 200 s / 1 event; C 60 s / 1; D 60 s crossing Feb/March.
# Total 670 s/7 unique events; 7 active local dates, 4 track IDs/4 artists.
# Months Jan160, Feb30, Mar30, Jul200, Dec250. Hour 02=360 (unique peak).
ORACLE_EVENTS=[
 {'event_id':'ev-cross-start','track_id':'oracle-A','title':'重逢','artist':'甲声','started_at':'2024-12-31T15:59:40Z','played_seconds':60},
 {'event_id':'ev-jan','track_id':'oracle-A','title':'重逢','artist':'甲声','started_at':'2025-01-20T18:15:00Z','played_seconds':120},
 {'event_id':'ev-dec','track_id':'oracle-A','title':'重逢','artist':'甲声','started_at':'2025-12-20T18:00:00Z','played_seconds':180},
 {'event_id':'ev-cross-end','track_id':'oracle-A','title':'重逢','artist':'甲声','started_at':'2025-12-31T15:59:50Z','played_seconds':25},
 {'event_id':'ev-other','track_id':'oracle-B','title':'重逢','artist':'乙声','started_at':'2025-07-20T03:00:00Z','played_seconds':200},
 {'event_id':'ev-night','track_id':'oracle-C','title':'夜灯','artist':'丙声','started_at':'2025-12-20T18:05:00Z','played_seconds':60},
 {'event_id':'ev-month','track_id':'oracle-D','title':'<img src=x onerror=alert(111)> 远方 / A Very Long Test Title 一二三四五六七八九十','artist':'丁声','started_at':'2025-02-28T15:59:30Z','played_seconds':60},
 {'event_id':'ev-excluded','track_id':'oracle-E','title':'不在本年','artist':'排除者','started_at':'2023-01-01T10:00:00Z','played_seconds':90},
 {'event_id':'ev-invalid','track_id':'oracle-A','title':'重逢','artist':'甲声','started_at':'2025-02-30T00:00:00Z','played_seconds':80},
]
ORACLE_EVENTS.append(dict(ORACLE_EVENTS[2]))

def import_json(page,records,playlist=False,partial_count=None):
    d=open_import(page);click(page,'mode-playlist' if playlist else 'mode-listening')
    if not playlist:
        wait(page,'import-year').fill('2025');wait(page,'import-timezone').select_option('480')
    if playlist and partial_count is not None:wait(page,'expected-count').fill(str(partial_count))
    wait(page,'import-text').fill(json.dumps(records,ensure_ascii=False));page.get_by_role('button',name='核对数据').click()
    expect(wait(page,'import-preview')).to_be_visible()
    if playlist and partial_count is not None:wait(page,'accept-incomplete').check()
    click(page,'confirm-import');chapter(page,1)
    return d

def story(page,rec,chapter_label,testid=None):
    ch=page.locator('[data-testid=chapter]');expect(ch).to_be_visible()
    loc=page.get_by_test_id(testid) if testid is not None else ch
    assert_(loc.count()==1,f'{chapter_label}: missing narrative {testid}')
    expect(loc).to_be_visible();s=loc.inner_text();assert_(len(s.strip())>0,f'{chapter_label}: empty narrative')
    rec.setdefault('story',[]).append({'chapter':chapter_label,'testid':testid,'text':s,'whole':ch.inner_text()});return s

def annual_case(page,rec,out,label,baseline=False):
    import_json(page,ORACLE_EVENTS)
    expect(wait(page,'source-badge')).to_contain_text('我的播放记录')
    expect(wait(page,'days')).to_have_text('7');expect(wait(page,'track-count')).to_have_text('4');expect(wait(page,'artist-count')).to_have_text('4')
    expect(chapter(page,1)).to_contain_text('11 分 10 秒')
    labels=page.locator('.month-column').evaluate_all('(els)=>els.map(e=>e.title)');rec['monthLabels']=labels
    assert_(labels[0]=='1月：2 分 40 秒' and labels[1]=='2月：30 秒' and labels[2]=='3月：30 秒' and labels[6]=='7月：3 分 20 秒' and labels[11]=='12月：4 分 10 秒','monthly graph differs from independent interval oracle')
    copy=story(page,rec,'II',None if baseline else 'story-year')
    if not baseline:assert_('5 个月' in copy and '12 月' in copy and re.search(r'时长最多|时长最长',copy),'month narrative is not supported by oracle')
    settled_capture(page,rec,out,label+'-02',True)
    next_(page,2);expect(wait(page,'peak-hour')).to_contain_text('02:00');expect(chapter(page,2)).to_contain_text('6 分 00 秒')
    copy=story(page,rec,'III',None if baseline else 'story-hour')
    if not baseline:assert_('02:00' in copy and '时长最多' in copy and '记录' in copy,'peak narrative is not supported by local-hour oracle')
    settled_capture(page,rec,out,label+'-03',True)
    next_(page,3);click(page,'hour-2');verify_hour(page,2);copy=story(page,rec,'IV-02',None if baseline else 'story-selected-hour')
    if not baseline:assert_('2 首不同的歌' in copy,'per-hour narrative confuses events with unique tracks')
    settled_capture(page,rec,out,label+'-04-02',True)
    click(page,'hour-9');verify_hour(page,9);story(page,rec,'IV-09',None if baseline else 'story-selected-hour');expect(chapter(page,3)).to_contain_text('没有播放记录')
    next_(page,4);expect(wait(page,'featured-track')).to_have_text('重逢');expect(chapter(page,4)).to_contain_text('4 次有效播放');expect(chapter(page,4)).to_contain_text('2025-01-01');expect(chapter(page,4)).to_contain_text('2025-12-31')
    copy=story(page,rec,'V-A',None if baseline else 'story-song')
    if not baseline:assert_('4 次有效播放' in copy and '1 月' in copy and '12 月' in copy,'repeat/month narrative unsupported by interval oracle')
    settled_capture(page,rec,out,label+'-05-A',True)
    if baseline:page.get_by_role('button',name='下一首').click()
    else:
        search=wait(page,'record-search');search.fill('乙声');result=page.get_by_test_id('record-result').filter(has_text='乙声');expect(result).to_be_visible();result.click()
    expect(wait(page,'featured-track')).to_have_text('重逢');expect(chapter(page,4)).to_contain_text('乙声');expect(chapter(page,4)).to_contain_text('1 次有效播放')
    copy=story(page,rec,'V-B',None if baseline else 'story-song')
    if not baseline:assert_('1 次有效播放' in copy and '4 次' not in copy,'same-title track got another ID count')
    settled_capture(page,rec,out,label+'-05-B',True)
    if not baseline:
        search=wait(page,'record-search');search.fill('Very Long Test Title');search.press('Enter');expect(wait(page,'featured-track')).to_contain_text('Very Long Test Title')
        assert_(page.locator('.track-copy img').count()==0,'imported markup instantiated an IMG instead of escaped text')
        story(page,rec,'V-long','story-song');settled_capture(page,rec,out,label+'-05-long',True)
    next_(page,5);expect(chapter(page,5)).to_contain_text('02:00')
    for h in (7,2,23):
        r=wait(page,'memory-range');r.focus();r.press('Home')
        # Real native Keypress sequence; click track is handled by dedicated endpoint test.
        r.press('End') if h==23 else [r.press('ArrowRight') for _ in range(h)]
        verify_hour(page,h,'memory-hour');story(page,rec,f'VI-{h}',None if baseline else 'story-memory')
    settled_capture(page,rec,out,label+'-06',True)
    note=wait(page,'memory-note')
    if baseline:note.fill('仅为 QA 生成的真实可编辑文字。')
    else:
        # A suggested default short note is displayed as placeholder but actual
        # input remains blank; exported PNG must contain that SAME note.
        assert_(note.input_value()=='','note was not blank by default')
        suggestion=note.get_attribute('placeholder');assert_(suggestion and '02:00' in suggestion and '23:00' in suggestion and len(suggestion)<=40,'postcard suggestion does not represent peak/chosen contrast or exceeds 40 chars')
        rec['defaultNote']=suggestion
    click(page,'generate-postcard');chapter(page,6);copy=story(page,rec,'VII',None if baseline else 'story-postcard')
    if not baseline:assert_('02:00' in copy and '23:00' in copy and '却' in copy,'chosen memory and actual peak incorrectly conflated')
    rec['postcard']=postcard(page,out,label+'-07');settled_capture(page,rec,out,label+'-07',True)
    if not baseline and label=='annual-320':
        page.get_by_role('button',name='重新选择时间').click();chapter(page,5)
        note=wait(page,'memory-note');expect(note).to_have_value('');note.fill(suggestion)
        click(page,'generate-postcard');chapter(page,6);explicit=postcard(page,out,label+'-07-explicit')
        import numpy as np
        p1=np.asarray(Image.open(rec['postcard']).convert('RGB'))
        p2=np.asarray(Image.open(explicit).convert('RGB'))
        assert_(np.array_equal(p1,p2),'default-note exported PNG is not pixel-identical to its visible text explicitly entered')
        page.get_by_role('button',name='重新选择时间').click();chapter(page,5);wait(page,'memory-note').fill('仅为 QA 生成的真实可编辑文字。')
        click(page,'generate-postcard');chapter(page,6);custom=postcard(page,out,label+'-07-custom')
        p3=np.asarray(Image.open(custom).convert('RGB'))
        assert_(np.array_equal(p1[:1100],p3[:1100]) and np.count_nonzero(p1[1200:1350]!=p3[1200:1350])>200,'custom note failed to replace default in actual PNG note region')
        rec['postcardProof']={'defaultEqualsExplicitAllPixels':True,'customNoteChangedOnlyLowerRegion':True,'explicit':explicit,'custom':custom}
        page.get_by_role('button',name='重新选择时间').click();chapter(page,5);wait(page,'memory-note').fill('')
        r=wait(page,'memory-range');r.focus();r.press('Home');r.press('ArrowRight');r.press('ArrowRight');verify_hour(page,2,'memory-hour')
        click(page,'generate-postcard');chapter(page,6)
        same=story(page,rec,'VII-matches-peak','story-postcard');assert_('02:00' in same and '这里' in same and '23:00' not in same and same!=copy,'memory equal-peak branch remained stale or fabricated contrast')
        rec['postcardSamePeak']=postcard(page,out,label+'-07-same-peak')

def playlist_records():
    items=[{'track_id':f'qa-collection-{i:03}','title':f'测试曲目 {i:03}','artist':'集合作者','duration_seconds':120} for i in range(1,231)]
    items[10]={'track_id':'qa-collection-011','title':'同名曲','artist':'甲声','duration_seconds':60}
    items[220]={'track_id':'qa-collection-221','title':'同名曲','artist':'乙声','duration_seconds':90}
    items[228]={'track_id':'qa-collection-229','title':'Last song 229 远处的灯','artist':'尾端测试者','duration_seconds':180}
    return items

def search_case(page,rec,out,label):
    import_json(page,playlist_records(),playlist=True,partial_count=235)
    expect(wait(page,'source-badge')).to_contain_text('我的收藏歌单')
    expect(wait(page,'playlist-track-count')).to_have_text('230');expect(wait(page,'playlist-coverage')).to_contain_text('缺 5 首')
    copy=story(page,rec,'playlist-II','story-year');assert_('230' in copy and '收藏不等于' in copy,'partial collection copied unverified listening data');next_(page,2);expect(chapter(page,2)).to_contain_text('不推断听歌钟点');story(page,rec,'playlist-III')
    next_(page,3);click(page,'hour-7');verify_hour(page,7)
    # Actual local search beyond initial native select cap, assign independently.
    page.get_by_label('筛选收藏歌曲').fill('Last song 229')
    wait(page,'assign-song').select_option('qa-collection-229');click(page,'assign-confirm');expect(chapter(page,3)).to_contain_text('Last song 229')
    story(page,rec,'playlist-IV');next_(page,4)
    search=wait(page,'record-search');search.fill('同名曲');results=page.get_by_test_id('record-result');expect(results).to_have_count(2)
    first=results.first;second=results.last;ids=[first.get_attribute('data-track-id'),second.get_attribute('data-track-id')]
    assert_(set(ids)=={'qa-collection-011','qa-collection-221'},f'duplicate title collapsed or misrepresented: {ids}')
    search.press('Enter');expect(wait(page,'featured-track')).to_have_text('同名曲');expect(chapter(page,4)).to_contain_text('甲声')
    search.fill('乙声');expect(results).to_have_count(1);results.first.focus();results.first.press('Enter');expect(wait(page,'featured-track')).to_have_text('同名曲');expect(chapter(page,4)).to_contain_text('乙声')
    # Navigation index follows jump, not filtered result position. Next actual index 222, previous returns selected ID.
    page.get_by_role('button',name='下一首').click();expect(wait(page,'featured-track')).to_have_text('测试曲目 222');page.get_by_role('button',name='上一首').click();expect(wait(page,'featured-track')).to_have_text('同名曲')
    search.fill('  LAST SONG 229  ');search.press('Enter');expect(wait(page,'featured-track')).to_contain_text('Last song 229')
    search.fill('not-existing-zzzzz');expect(results).to_have_count(0);expect(wait(page,'record-search-status')).to_be_visible();expect(wait(page,'featured-track')).to_contain_text('Last song 229');search.press('Escape');expect(search).to_have_value('')
    rec['searchProof']={'sameTitleIds':ids,'beyondCap':229,'caseAndSpaceInsensitive':True,'noMatchKeptSelection':True,'keyboardAndButtons':True}
    copy=story(page,rec,'playlist-V','story-song');assert_('收藏' in copy and '听过几次' in copy and re.search(r'不|空白|猜测',copy) and '有效播放' not in copy,'playlist invented repeat counts');settled_capture(page,rec,out,label+'-search',True)
    next_(page,5);r=wait(page,'memory-range');r.focus();r.press('Home');[r.press('ArrowRight') for _ in range(7)];verify_hour(page,7,'memory-hour')
    story(page,rec,'playlist-VI','story-memory');expect(chapter(page,5)).to_contain_text('Last song 229')
    # Change song independent of assignment via existing memory filter.
    page.get_by_label('筛选纪念歌曲').fill('乙声');wait(page,'memory-song').select_option('qa-collection-221')
    click(page,'generate-postcard');chapter(page,6);copy=story(page,rec,'playlist-VII','story-postcard');assert_('07:00' in copy and '收藏没有播放钟点' in copy,'playlist closing mixed playback history');rec['postcard']=postcard(page,out,label+'-card')
    settled_capture(page,rec,out,label+'-postcard',True)

def duration_geometry(page):
    # Native Range rectangles, not guessed character widths; actual rendered
    # number and unit must overlap in y, including when the number is larger.
    return page.evaluate("""()=>{
      const selectors=['.metric-hero','.metric-caption','.paper-note b','.hour-detail b','.track-copy small','.artist-row span'];
      const boxes=[];
      for(const e of document.querySelectorAll(selectors.join(','))){
        if(!e.getBoundingClientRect().width||!e.getBoundingClientRect().height)continue;
        const walker=document.createTreeWalker(e,NodeFilter.SHOW_TEXT);
        let node,positions=[],full='';
        while(node=walker.nextNode()){const start=full.length;full+=node.nodeValue;positions.push({node,start,end:full.length});}
        const rects=(a,b)=>{
          const pos=(i,isEnd)=>positions.find(x=>isEnd?(x.start<i&&i<=x.end):(x.start<=i&&i<x.end));
          const x=pos(a,false),y=pos(b,true);if(!x||!y)return [];
          const r=document.createRange();r.setStart(x.node,a-x.start);r.setEnd(y.node,b-y.start);
          return [...r.getClientRects()].filter(q=>q.width>0&&q.height>0).map(q=>q.toJSON())
        };
        for(const m of full.matchAll(/([0-9][0-9,.]*)([\\s\\u00a0]*)(小时|分钟|分|秒)/g)){
          const a=m.index,b=a+m[1].length,c=b+m[2].length,d=c+m[3].length;
          const ns=rects(a,b),us=rects(c,d);if(!ns.length||!us.length)continue;
          const nr=ns[ns.length-1],ur=us[0];
          const overlap=Math.max(0,Math.min(nr.bottom,ur.bottom)-Math.max(nr.top,ur.top));
          boxes.push({selector:e.className,part:m[0],text:full,number:ns,unit:us,overlap,
            split:overlap<=0.5||us.some(v=>Math.abs(v.top-ur.top)>2),
            outside:[...ns,...us].some(v=>v.left < -1 || v.right > innerWidth+1)});
        }
      }
      return boxes;
    }""")
def metric_stress_case(page,rec,out,label,baseline=False):
    # Exact original reproducible stress fixture (10001 valid distinct IDs,
    # 240000.9h accumulated overlapping observations), generated locally.
    records=[{'event_id':f'stress{i}','track_id':'metric','title':'长时长样本','artist':'本地测试',
        'started_at':'2026-01-01T00:00:00+08:00','played_seconds':86400 if i<10000 else 3240} for i in range(10001)]
    d=open_import(page);click(page,'mode-listening');wait(page,'import-year').fill('2026')
    fixture=out/'stress-10001.json';fixture.write_text(json.dumps(records,ensure_ascii=False,separators=(',',':')),encoding='utf8')
    # Upload via the actual file picker instead of slow Playwright textarea injection.
    page.get_by_test_id('import-file').set_input_files(str(fixture.resolve()))
    expect(wait(page,'import-preview')).to_be_visible(timeout=30000)
    click(page,'confirm-import');chapter(page,1);expect(wait(page,'total-duration')).to_contain_text('240000.9');page.wait_for_timeout(200)
    all_boxes=[]
    all_boxes.extend([dict(chapter=1,**q) for q in duration_geometry(page)])
    settled_capture(page,rec,out,label+'-metric',True)
    next_(page,2);all_boxes.extend([dict(chapter=2,**q) for q in duration_geometry(page)])
    next_(page,3);click(page,'hour-0');verify_hour(page,0);all_boxes.extend([dict(chapter=3,**q) for q in duration_geometry(page)])
    settled_capture(page,rec,out,label+'-hour-detail',True)
    next_(page,4);all_boxes.extend([dict(chapter=4,**q) for q in duration_geometry(page)])
    rec['durationGeometry']=all_boxes
    assert_(len(all_boxes)>=8,f'not enough rendered duration tokens: {len(all_boxes)}')
    detached=[d for d in all_boxes if d['split'] or d['outside']]
    rec['detachedUnits']=detached
    if baseline:assert_(len(detached)>0,'original unit orphan not reproduced in stress case')
    else:assert_(len(detached)==0,f'units split or clipped: {detached}')

def import_race_case(page,rec,out,label):
    # Introduce deterministic I/O ordering at the native File API, not in Vue
    # refs/state. Each promise still calls the browser's original File.text.
    page.evaluate('''()=>{const original=File.prototype.text;window.__indRead={};
      File.prototype.text=function(){
        if(!this.name.startsWith('oracle-delay-'))return original.call(this);
        return new Promise((resolve,reject)=>{
          window.__indRead[this.name]=()=>original.call(this).then(resolve,reject)
        })}}''')
    def put(name,items):
        wait(page,'import-file').set_input_files({'name':name,'mimeType':'application/json','buffer':json.dumps(items,ensure_ascii=False).encode()})
        page.wait_for_function('(n)=>typeof window.__indRead[n]==="function"',arg=name)
    def release(name):
        page.evaluate('(n)=>{const f=window.__indRead[n];delete window.__indRead[n];return f()}',name)
        page.wait_for_timeout(150)
    def fav(title,id):return [{'track_id':id,'title':title,'artist':'QA 原创样本','duration_seconds':90}]
    d=open_import(page);click(page,'mode-playlist')
    a='oracle-delay-first.json';b='oracle-delay-second.json';latest=fav('最后选中的文件','file-b')
    put(a,fav('较早选择的文件','file-a'));put(b,latest)
    wait(page,'playlist-link').fill('https://music.163.com/playlist?id=12345');wait(page,'expected-count').fill('1')
    assert_(not wait(page,'confirm-import').is_enabled(),'pending read enabled confirmation without valid data')
    release(b);expect(wait(page,'confirm-import')).to_be_enabled();assert_(json.loads(wait(page,'import-text').input_value())==latest,'metadata edits canceled active file read')
    release(a);assert_(json.loads(wait(page,'import-text').input_value())==latest,'late first file overwrote second selected file')
    click(page,'confirm-import');chapter(page,1);expect(wait(page,'playlist-track-count')).to_have_text('1')
    next_(page,2);next_(page,3);next_(page,4);expect(wait(page,'featured-track')).to_have_text('最后选中的文件')
    rec['importOrdering']={'metadataEditRetainedLatestFile':True,'lateOlderFileDidNotOverwrite':True,'latestTrackConfirmedInReport':True}
    # A later paste is another input, not a continuation of a former file.
    open_import(page);click(page,'mode-listening');wait(page,'import-year').fill('2025')
    c='oracle-delay-paste.json';put(c,[ORACLE_EVENTS[0]])
    latest_paste=[ORACLE_EVENTS[4],ORACLE_EVENTS[5]]
    wait(page,'import-text').fill(json.dumps(latest_paste,ensure_ascii=False));release(c)
    assert_(json.loads(wait(page,'import-text').input_value())==latest_paste,'stale native file overwrote pasted input')
    assert_(c not in page.locator('.file-input-row').inner_text(),'stale file name remained after paste')
    click(page,'confirm-import');chapter(page,1);expect(wait(page,'track-count')).to_have_text('2')
    rec['importOrdering']['pasteRemainedLatestSource']=True

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--dist',required=True);ap.add_argument('--output',required=True);ap.add_argument('--baseline',action='store_true');ap.add_argument('--only',default='');ap.add_argument('--mount',default='')
    args=ap.parse_args();out=pathlib.Path(args.output);out.mkdir(parents=True,exist_ok=True)
    cases=[('endpoints-desktop',(1440,900),partial(endpoints_case,baseline=args.baseline,touch=False)),('endpoints-mobile',(390,844),partial(endpoints_case,baseline=args.baseline,touch=True)),('annual-320',(320,720),partial(annual_case,baseline=args.baseline)),('annual-390',(390,844),partial(annual_case,baseline=args.baseline)),('annual-1366',(1366,768),partial(annual_case,baseline=args.baseline)),('annual-1440',(1440,900),partial(annual_case,baseline=args.baseline))]
    cases.append(('long-metric-320',(320,720),partial(metric_stress_case,baseline=args.baseline)))
    if not args.baseline:cases.extend([('playlist-search-390',(390,844),search_case),('import-race-390',(390,844),import_race_case)])
    records=[]
    with serve(pathlib.Path(args.dist).resolve(),args.mount) as base,sync_playwright() as p:
        browser=p.chromium.launch(headless=True,executable_path=os.environ.get('CHROMIUM_PATH','/tmp/chromium'),args=CHROMIUM_ARGS)
        for label,v,fn in cases:
            if args.only and label not in args.only.split(','):continue
            records.append(run(browser,base,out,label,v,fn,reduced=label.startswith('annual-') or label in ('playlist-search-390','long-metric-320','import-race-390')));(out/'v12-results.json').write_text(json.dumps(records,ensure_ascii=False,indent=2),encoding='utf8')
        browser.close()
    bad=[r['label'] for r in records if not r['completed'] or any(r[k] for k in ('issues','pageerrors','consoleErrors','badResponses','external','requestFailures'))]
    print('FAILURES:',bad);return int(bool(bad))
if __name__=='__main__':raise SystemExit(main())
