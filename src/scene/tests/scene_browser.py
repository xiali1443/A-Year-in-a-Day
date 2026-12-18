"""Optional browser evidence. Launch app via npm dev, pass URL + CHROMIUM_PATH."""
import os, sys
from pathlib import Path
from playwright.sync_api import sync_playwright
url=sys.argv[1] if len(sys.argv)>1 else 'http://127.0.0.1:5191'
output=Path(os.environ.get('SCENE_TEST_OUTPUT','./test-results/scene')); output.mkdir(exist_ok=True,parents=True)
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path=os.environ['CHROMIUM_PATH'],headless=True,args=['--no-sandbox','--disable-background-networking','--disable-component-update','--disable-sync','--no-first-run','--no-pings'])
    page=browser.new_page(viewport={'width':390,'height':844},device_scale_factor=1)
    page.route('**/*', lambda r: r.continue_() if r.request.url.startswith(url) or r.request.url.startswith(('blob:','data:')) else r.abort())
    page.add_init_script("""
    (() => {
      const A=window.AudioContext; if(!A)return;
      const state=window.__sceneAudioEvidence={contexts:[],started:0,ended:0,osc:0,buffer:0};
      window.AudioContext=class extends A{
        constructor(...args){super(...args);state.contexts.push(this);}
        createOscillator(){const node=super.createOscillator();state.osc++;watch(node);return node;}
        createBufferSource(){const node=super.createBufferSource();state.buffer++;watch(node);return node;}
      };
      function watch(node){const start=node.start.bind(node);node.start=(...args)=>{state.started++;return start(...args);};node.addEventListener('ended',()=>state.ended++);}
    })();
    """)
    errors=[]; responses=[]; page.on('pageerror',lambda e:errors.append(str(e)))
    page.on('response',lambda r:responses.append((r.url,r.status)))
    page.goto(url,wait_until='networkidle')
    scene=page.locator('.window-scene')
    page.wait_for_function("document.querySelector('.window-scene')?.dataset.sceneReady === 'true'")
    assert page.evaluate("window.__sceneAudioEvidence.contexts.length")==0
    scene.screenshot(path=str(output/'closed.png'))
    curtain=[(u,status) for u,status in responses if '/window-curtain.webp' in u]
    assert curtain and all(status==200 or status==304 for _,status in curtain),curtain
    print('Actual curtain responses:',curtain)
    page.get_by_test_id('start-demo').click()
    page.get_by_role('button',name='第 4 章 用手指拨动时间').click()
    for h in [0,6,7,10,12,15,18,20,22,23]:
        page.get_by_test_id(f'hour-{h}').click()
        page.wait_for_function("(h)=>document.querySelector('.window-scene')?.dataset.sceneHour === h.toFixed(3)", arg=h)
        page.wait_for_function("document.querySelector('.window-scene')?.dataset.sceneTransitioning === 'false'")
        scene.screenshot(path=str(output/f'hour-{h:02d}.png'))
    page.get_by_test_id('hour-18').click()
    page.wait_for_function("document.querySelector('.window-scene')?.dataset.motionActive==='true'")
    hash1=page.locator('.scene-effects').evaluate('c=>c.toDataURL()')
    page.wait_for_timeout(500)
    hash2=page.locator('.scene-effects').evaluate('c=>c.toDataURL()')
    assert hash1 != hash2,'actual masked water/fabric motion should change pixels'
    cadence=page.evaluate("""async ()=>{
      const ctx=document.querySelector('.scene-effects').getContext('2d');
      const original=ctx.clearRect;let count=0;ctx.clearRect=function(...args){count++;return original.apply(this,args);};
      const start=performance.now();await new Promise(r=>setTimeout(r,2000));const ms=performance.now()-start;
      ctx.clearRect=original;return {updates:count,seconds:ms/1000,hz:count*1000/ms};
    }""")
    print('Actual effect updates (390px headless Chromium, 2s measurement):',cadence)
    page.get_by_test_id('motion-toggle').click()
    page.wait_for_function("document.querySelector('.window-scene')?.dataset.motionActive==='false'")
    hash1=page.locator('.scene-effects').evaluate('c=>c.toDataURL()')
    page.wait_for_timeout(500)
    hash2=page.locator('.scene-effects').evaluate('c=>c.toDataURL()')
    assert hash1==hash2,'reduced motion should stop effect rendering'
    page.get_by_test_id('sound-toggle').click()
    page.wait_for_function("window.__sceneAudioEvidence.contexts.length===1 && window.__sceneAudioEvidence.contexts[0].state==='running'")
    for h in [18,7,12,22,7,18,0,23]:
        page.get_by_test_id(f'hour-{h}').click()
    result=page.evaluate("({contexts:window.__sceneAudioEvidence.contexts.length,voices:window.__sceneAudioEvidence.started-window.__sceneAudioEvidence.ended,osc:window.__sceneAudioEvidence.osc})")
    assert result['contexts']==1 and result['voices']<=6,result
    page.evaluate("Object.defineProperty(document,'hidden',{configurable:true,get:()=>true}); document.dispatchEvent(new Event('visibilitychange'))")
    page.wait_for_function("window.__sceneAudioEvidence.contexts[0].state==='suspended'")
    page.evaluate("Object.defineProperty(document,'hidden',{configurable:true,get:()=>false}); document.dispatchEvent(new Event('visibilitychange'))")
    page.wait_for_function("window.__sceneAudioEvidence.contexts[0].state==='running'")
    page.get_by_test_id('sound-toggle').click()
    page.wait_for_function("window.__sceneAudioEvidence.contexts[0].state==='suspended'")
    assert not errors, errors
    print('PASS scene anchors, intermediate scene frames, motion and reduced motion, one audio context & bounded voices under rapid scrubbing, simulated visibility suspend/resume, mute; no page errors.',result)
    browser.close()
