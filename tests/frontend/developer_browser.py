"""Targeted production-build regression for v1.2.0.
Run: python tests/frontend/developer_browser.py --output /tmp/year-v12-developer
Requires Python Playwright/Pillow and Chromium; CHROMIUM_PATH may override the
bundled executable. All test records are synthetic, browser access is local.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from playwright.sync_api import expect, sync_playwright

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tests/qa'))
from browser_qa import ARGS, serve, install_observers, chapter, click, next_, wait, wait_visual_settled, postcard

INIT='''(() => {
 const original=File.prototype.text;
 const releases=[];
 window.__slowReads=releases;
 File.prototype.text=function(){
   if(!this.name.startsWith('delayed-')) return original.call(this);
   return new Promise((resolve,reject)=>{
     releases.push(()=>original.call(this).then(resolve,reject));
   });
 };
})()'''

def payload(name,data):
    return {'name':name,'mimeType':'application/json','buffer':json.dumps(data,ensure_ascii=False).encode()}

def release_read(page):
    page.wait_for_function('window.__slowReads.length===1')
    page.evaluate('window.__slowReads.shift()()')
    # Actual promise continuation; leave enough time for native text() to settle.
    page.wait_for_timeout(300)

def open_import(page,playlist=False):
    click(page,'open-import')
    click(page,'mode-playlist' if playlist else 'mode-listening')

def listening(title,artist='测试甲',track_id='live-1',event_id='ev-1',date='2025-01-02T23:01:00+08:00'):
    return dict(event_id=event_id,track_id=track_id,title=title,artist=artist,started_at=date,played_seconds=120)

def favorite(title,artist='测试乙',track_id='fav-1'):
    return dict(track_id=track_id,title=title,artist=artist,duration_seconds=120)

def pasted(page,records):
    wait(page,'import-text').fill(json.dumps(records,ensure_ascii=False))

def run(page,out,result):
    # Test 1: changing collection metadata while a slow file reads must not
    # discard the actual file. Delay only simulated browser I/O, never Vue state.
    open_import(page,True)
    wait(page,'import-file').set_input_files(payload('delayed-collection.json',[favorite('文件里的收藏')]))
    expect(wait(page,'confirm-import')).to_be_disabled()
    wait(page,'playlist-link').fill('https://music.163.com/playlist?id=123456')
    wait(page,'expected-count').fill('1')
    expect(wait(page,'confirm-import')).to_be_disabled()
    release_read(page)
    expect(wait(page,'import-preview')).to_contain_text('已导入 1 首')
    expect(wait(page,'confirm-import')).to_be_enabled()
    click(page,'confirm-import');chapter(page,1)
    expect(wait(page,'playlist-track-count')).to_have_text('1')
    result['metadataEditKeptFile']=True

    # Test 2: a delayed file cannot overwrite a later paste in same mode.
    open_import(page,False)
    wait(page,'import-year').fill('2025')
    wait(page,'import-file').set_input_files(payload('delayed-old.json',[listening('不应进入报告的旧文件')]))
    page.wait_for_function('window.__slowReads.length===1')
    records=[listening('同名的歌','测试甲','a','e-a'),
             listening('同名的歌','测试乙','b','e-b','2025-12-31T02:03:00+08:00')]
    pasted(page,records)
    expect(wait(page,'confirm-import')).to_be_enabled()
    assert 'delayed-old.json' not in page.locator('.file-input-row').inner_text()
    release_read(page)
    assert json.loads(wait(page,'import-text').input_value())==records
    click(page,'confirm-import');chapter(page,1)
    expect(wait(page,'track-count')).to_have_text('2')
    result['lateFileCannotOverridePaste']=True

    # Test 3: switching tab cancels old file; later collection import survives.
    open_import(page,False)
    wait(page,'import-file').set_input_files(payload('delayed-tab.json',[listening('不应进入新模式的文件')]))
    page.wait_for_function('window.__slowReads.length===1')
    click(page,'mode-playlist')
    fav=[favorite('同名收藏','甲声','f-a'),favorite('同名收藏','乙声','f-b'),favorite('远处的灯','丙声','f-c')]
    pasted(page,fav);wait(page,'expected-count').fill('3')
    release_read(page)
    assert json.loads(wait(page,'import-text').input_value())==fav
    click(page,'confirm-import');chapter(page,1)
    expect(wait(page,'playlist-track-count')).to_have_text('3')
    result['lateFileCannotOverrideMode']=True

    # Test 4: close/reopen cancels outstanding read.
    open_import(page,True)
    wait(page,'import-file').set_input_files(payload('delayed-close.json',[favorite('已关闭文件')]))
    page.wait_for_function('window.__slowReads.length===1')
    page.get_by_role('button',name='关闭导入窗口').click()
    open_import(page,True)
    expect(wait(page,'import-text')).to_have_value('')
    release_read(page)
    expect(wait(page,'import-text')).to_have_value('')
    page.get_by_role('button',name='关闭导入窗口').click()
    result['lateFileCannotOverrideReopenedDialog']=True

    # Test 5: keyboard search moves focus to a real result button; jump selects
    # actual ID and restores focus. Native next/previous still use true order.
    next_(page,2);next_(page,3);next_(page,4)
    search=wait(page,'record-search')
    search.fill('同名收藏')
    results=page.get_by_test_id('record-result')
    expect(results).to_have_count(2)
    search.press('ArrowDown');expect(results.first).to_be_focused()
    results.first.press('Tab');expect(results.last).to_be_focused()
    assert results.last.get_attribute('data-track-id')=='f-b'
    results.last.press('Enter');expect(search).to_be_focused()
    expect(wait(page,'featured-track')).to_have_text('同名收藏')
    expect(chapter(page,4)).to_contain_text('乙声')
    page.get_by_role('button',name='下一首').click()
    expect(wait(page,'featured-track')).to_have_text('远处的灯')
    search.fill('不存在');expect(results).to_have_count(0)
    expect(wait(page,'record-search-status')).to_contain_text('没有匹配')
    search.press('Escape');expect(search).to_have_value('')
    assert page.evaluate('document.documentElement.scrollWidth===innerWidth')
    search.fill('同名收藏')
    search.scroll_into_view_if_needed();page.wait_for_timeout(200)
    page.screenshot(path=str(out/'320-search-results.png'),full_page=True)
    search.press('Escape')
    result['keyboardSearchIdentityAndFocus']=True

    # Test 6: actual generated PNG switches correctly after assigned song at
    # the chosen hour changes; prior card image must not remain stale.
    page.locator('.chapter-dots button').nth(3).click();chapter(page,3)
    click(page,'hour-7');wait(page,'assign-song').select_option('f-a');click(page,'assign-confirm')
    page.locator('.chapter-dots button').nth(5).click();chapter(page,5)
    slider=wait(page,'memory-range');slider.focus();slider.press('Home')
    for _ in range(7): slider.press('ArrowRight')
    expect(wait(page,'memory-hour')).to_contain_text('07:00')
    expect(wait(page,'memory-song')).to_contain_text('同名收藏')
    click(page,'generate-postcard');chapter(page,6)
    first=postcard(page,out,'first-card')
    page.locator('.chapter-dots button').nth(3).click();chapter(page,3)
    wait(page,'assign-song').select_option('f-c');click(page,'assign-confirm')
    page.locator('.chapter-dots button').nth(6).click();chapter(page,6)
    second=postcard(page,out,'new-card')
    assert Path(first).read_bytes()!=Path(second).read_bytes()
    from PIL import Image,ImageChops
    first_img=Image.open(first).convert('RGB');second_img=Image.open(second).convert('RGB')
    delta=ImageChops.difference(first_img,second_img).getbbox()
    assert delta is not None and delta[1]>=1100,delta
    page.locator('.chapter-dots button').nth(5).click();chapter(page,5)
    expect(wait(page,'memory-song').locator('option').first).to_have_text('当前代表歌曲：远处的灯')
    wait(page,'memory-song').select_option('f-c')
    click(page,'generate-postcard');chapter(page,6)
    explicit=postcard(page,out,'explicit-card')
    assert ImageChops.difference(second_img,Image.open(explicit).convert('RGB')).getbbox() is None
    result['changedAssignmentRegeneratesCard']={'changedTitleBounds':delta,'defaultEqualsExplicitAllPixels':True}
    wait_visual_settled(page)
    page.screenshot(path=str(out/'320-postcard.png'),full_page=True)

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--dist',default=str(ROOT/'dist'));ap.add_argument('--output',required=True);ap.add_argument('--chromium',default=os.environ.get('CHROMIUM_PATH','/tmp/chromium'));a=ap.parse_args()
    out=Path(a.output);out.mkdir(parents=True,exist_ok=True)
    rec={'external':[],'pageerrors':[],'consoleErrors':[],'badResponses':[],'requestFailures':[]}
    with serve(Path(a.dist)) as url,sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=a.chromium,args=ARGS+['--enable-unsafe-swiftshader','--use-gl=angle','--use-angle=swiftshader','--ignore-gpu-blocklist'])
        ctx=browser.new_context(viewport={'width':320,'height':720},is_mobile=True,has_touch=True,reduced_motion='reduce')
        ctx.add_init_script(INIT);page=ctx.new_page();install_observers(ctx,page,url,rec)
        try:
            page.goto(url);run(page,out,rec)
            assert not any(rec[k] for k in ('external','pageerrors','consoleErrors','badResponses','requestFailures')),rec
        finally:
            (out/'developer-results.json').write_text(json.dumps(rec,ensure_ascii=False,indent=2))
            browser.close()
    print(json.dumps(rec,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
