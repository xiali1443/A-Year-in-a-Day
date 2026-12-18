"""User-entry browser regression for the v1.1.1 comfort transition.
Run against a static build with CHROMIUM_PATH and optionally SCENE_TEST_OUTPUT.
"""
import json, os, sys
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

URL=sys.argv[1] if len(sys.argv)>1 else 'http://127.0.0.1:5191/'
OUT=Path(os.environ.get('SCENE_TEST_OUTPUT','./test-results/scene-comfort'))
OUT.mkdir(parents=True,exist_ok=True)

with sync_playwright() as p:
    browser=p.chromium.launch(executable_path=os.environ['CHROMIUM_PATH'],headless=True,args=['--no-sandbox','--disable-background-networking','--disable-component-update','--disable-sync','--no-first-run','--no-pings'])
    w,h=map(int,os.environ.get('SCENE_VIEWPORT','390x844').split('x'))
    page=browser.new_page(viewport={'width':w,'height':h},device_scale_factor=1)
    page.route('**/*',lambda r:r.continue_() if r.request.url.startswith(URL) or r.request.url.startswith(('blob:','data:')) else r.abort())
    # Observe actual art draw calls; never adjust app state or motion timing.
    page.add_init_script("""(()=>{const draw=CanvasRenderingContext2D.prototype.drawImage;
        window.__sceneDraws=[];
        CanvasRenderingContext2D.prototype.drawImage=function(im,...args){
          if(this.canvas.classList.contains('scene-canvas')){
            window.__sceneDraws.push({t:performance.now(),src:im.getAttribute?.('src')??'',alpha:this.globalAlpha});
          }
          return draw.call(this,im,...args);
        };})()""")
    errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
    page.goto(URL,wait_until='networkidle')
    scene=page.locator('.window-scene');canvas=scene.locator('.scene-canvas')
    expect(scene).to_have_attribute('data-scene-ready','true',timeout=15000)
    page.get_by_test_id('start-demo').click()
    page.get_by_role('button',name='第 4 章 用手指拨动时间').click()
    slider=page.get_by_test_id('timeline-range')
    slider.scroll_into_view_if_needed()
    def click_hour(h):page.get_by_test_id(f'hour-{h}').click()
    def settle(h):
        expect(scene).to_have_attribute('data-scene-hour',f'{h:.3f}')
        expect(scene).to_have_attribute('data-scene-transitioning','false')
    def base_hash():return canvas.evaluate('c=>c.toDataURL()')
    click_hour(22);settle(22);night=base_hash()
    page.evaluate('window.__sceneDraws=[]')
    click_hour(7)
    expect(scene).to_have_attribute('data-scene-transitioning','true')
    page.wait_for_timeout(200)
    intermediate=base_hash();assert intermediate!=night,'fade should visibly advance'
    scene.screenshot(path=str(OUT/'direct-midpoint.png'))
    settle(7);dawn=base_hash();assert intermediate!=dawn
    draws=page.evaluate('window.__sceneDraws')
    assert draws and all('window-dawn.webp' in d['src'] or 'window-night.webp' in d['src'] for d in draws),draws
    assert len(draws)>=16,'too few actual intermediate image draws'
    # First active fade while dragging pauses the actual base image. Selected
    # report time may change, but no bright intermediate hours are rendered.
    click_hour(22);expect(scene).to_have_attribute('data-scene-transitioning','true')
    page.wait_for_timeout(160)
    box=slider.bounding_box();assert box
    x=box['x']+box['width']*.48;y=box['y']+box['height']/2
    page.mouse.move(x,y);page.mouse.down()
    expect(page.get_by_test_id('experience')).to_have_attribute('data-scrubbing','true')
    frozen=base_hash();page.wait_for_timeout(250)
    page.mouse.move(box['x']+box['width']*.78,y,steps=8)
    page.wait_for_timeout(200)
    assert base_hash()==frozen,'scrub changed displayed base image'
    expect(scene).to_have_attribute('data-motion-active','false')
    page.mouse.up()
    expect(page.get_by_test_id('experience')).to_have_attribute('data-scrubbing','false')
    h=round(float(slider.input_value()));settle(h)
    assert base_hash()!=frozen
    # Retarget quickly; eventually exact keyframe pixels, no independent fade
    # or stale delayed operation commits a previous destination.
    for h in [12,0,18,22,7]:
        click_hour(h);page.wait_for_timeout(105)
    settle(7);assert base_hash()==dawn,'rapid retarget does not reach exact dawn'
    page.wait_for_timeout(650);assert base_hash()==dawn,'late stale target changed final scene'
    click_hour(22);expect(scene).to_have_attribute('data-scene-transitioning','true')
    page.get_by_test_id('motion-toggle').click();settle(22)
    assert base_hash()==night,'reduce motion paused instead of settling exact target'
    click_hour(7);settle(7);assert base_hash()==dawn
    expect(scene).to_have_attribute('data-motion-active','false')
    assert not errors,errors
    evidence={'viewport':[w,h],'status':'PASS','observedDrawCalls':len(draws),'drawSpanMs':draws[-1]['t']-draws[0]['t'],'sourceKeys':sorted(set(d['src'] for d in draws)),'exactAnchorAfterRetarget':True,'scrubFrozen':True,'reducedMotionExact':True,'pageErrors':errors}
    (OUT/'direct-fade-results.json').write_text(json.dumps(evidence,indent=2))
    print(json.dumps(evidence,indent=2));browser.close()
