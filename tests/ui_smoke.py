from pathlib import Path
from playwright.sync_api import Error, sync_playwright
import os, re, subprocess, sys
ROOT=Path(__file__).resolve().parents[1]
HTML=Path(os.environ.get('APP_HTML',ROOT/'index.html')).resolve()
def syntax_check():
    s=HTML.read_text(encoding='utf-8')
    for i,script in enumerate(re.findall(r'<script(?:\s[^>]*)?>(.*?)</script\s*>',s,re.S|re.I)):
        # Exclude non-JavaScript script payloads.
        if not script.strip(): continue
        subprocess.run(['node','--check','-'],input=script.encode('utf8'),check=True,capture_output=True)
def launch_browser(chromium):
    options = dict(headless=True, args=['--mute-audio', '--disable-background-networking',
                                       '--disable-sync', '--no-first-run'])
    executable = os.environ.get('CHROMIUM_PATH')
    if executable:
        return chromium.launch(executable_path=executable, **options)
    try:
        return chromium.launch(**options)
    except Error as exc:
        # Preserve existing Windows setups with system Chrome but no downloaded
        # Playwright browser. Do not hide other genuine browser-launch failures.
        if sys.platform != 'win32' or "Executable doesn't exist at" not in str(exc):
            raise
        return chromium.launch(channel='chrome', **options)

def main():
    syntax_check()
    with sync_playwright() as p:
        browser=launch_browser(p.chromium)
        ctx=browser.new_context(viewport={'width':1280,'height':900},offline=True)
        ctx.route("http**://**/*",lambda r:r.abort())
        ctx.add_init_script("HTMLMediaElement.prototype.play = function(){ return Promise.resolve(); }; window.AudioContext = undefined; window.webkitAudioContext = undefined;")
        page=ctx.new_page()
        errors=[]; page.on('pageerror',lambda e:errors.append(str(e)))
        page.goto(HTML.as_uri(),wait_until='domcontentloaded')
        page.wait_for_selector('#welcomeModal.show')
        results=[]
        def check(name, v):
            assert v,name
            results.append(name)
        check('welcome focuses internal control',page.evaluate("document.activeElement.id==='askGuideNo'"))
        page.keyboard.press('Alt+s')
        check('modal blocks Alt+S and scenic mode', page.evaluate("!document.body.classList.contains('is-scenic') && document.getElementById('v179Panel').hasAttribute('hidden')"))
        page.keyboard.press('Tab')
        check('welcome Tab stays inside dialog',page.evaluate("document.getElementById('welcomeModal').contains(document.activeElement)"))
        page.keyboard.press('Escape')
        check('Escape dismisses welcome',page.locator('#welcomeModal').evaluate("(n)=>!n.classList.contains('show')"))
        page.wait_for_selector('#v179Fab')
        page.keyboard.press('Alt+s')
        check('Alt+S only opens score panel',page.evaluate("!document.body.classList.contains('is-scenic') && !document.getElementById('v179Panel').hasAttribute('hidden') && document.getElementById('v179Fab').getAttribute('aria-expanded')==='true'"))
        page.keyboard.press('Escape')
        check('Escape closes panel and synchronizes expanded state',page.evaluate("document.getElementById('v179Panel').hasAttribute('hidden') && document.getElementById('v179Fab').getAttribute('aria-expanded')==='false'"))
        page.keyboard.press('Alt+w')
        check('Alt+W opens panel and synchronizes expanded state',page.evaluate("!document.getElementById('v179Panel').hasAttribute('hidden') && document.getElementById('v179Fab').getAttribute('aria-expanded')==='true'"))
        page.keyboard.press('Escape')
        page.locator("#topHelpBtn").focus();page.locator("#topHelpBtn").click()
        check('guidebook receives focus',page.evaluate("document.activeElement.id==='guidebookCloseX'"))
        page.keyboard.press('Alt+s')
        check('guidebook blocks score panel',page.evaluate("document.getElementById('v179Panel').hasAttribute('hidden')"))
        page.keyboard.press('Shift+Tab')
        check('guidebook backwards Tab stays within modal',page.evaluate("document.getElementById('guidebookModal').contains(document.activeElement)"))
        page.keyboard.press('Escape')
        check('guidebook closes and focus restored',page.evaluate("document.activeElement.id==='topHelpBtn' && !document.getElementById('guidebookModal').classList.contains('show')"))
        page.evaluate("var x=document.createElement('input');x.id='offlineProbe';document.body.appendChild(x);x.focus()")
        page.keyboard.press('Alt+s')
        check('Alt+S ignored while editing',page.evaluate("document.getElementById('v179Panel').hasAttribute('hidden')"))
        page.evaluate("document.getElementById('offlineProbe').remove();")
        # Fast alternating input sources on the same event loop.
        for i in range(8):
            page.keyboard.press('Alt+s')
            check('rapid panel open '+str(i),page.evaluate("!document.getElementById('v179Panel').hasAttribute('hidden') && document.getElementById('v179Fab').getAttribute('aria-expanded')==='true'"))
            page.locator('#v179CloseBtn').click()
            check('rapid panel button close '+str(i),page.evaluate("document.getElementById('v179Panel').hasAttribute('hidden') && document.getElementById('v179Fab').getAttribute('aria-expanded')==='false'"))
        for i in range(3):
            page.locator('#topHelpBtn').click()
            page.keyboard.press('Escape')
            check('repeat modal focus '+str(i),page.evaluate("document.activeElement.id==='topHelpBtn'"))
        for key,tab in [('2','ledger'),('3','breed'),('4','archive'),('1','desk')]*2:
            page.keyboard.press(key)
            check('rapid nav '+tab,page.evaluate("document.body.getAttribute('data-active-tab')",)==tab)
        page.wait_for_timeout(3300)
        check('score floating mini toggle only once after repeated boot',page.evaluate("var f=document.getElementById('v179Fab');var old=f.classList.contains('v180-mini');f.dispatchEvent(new MouseEvent('dblclick',{bubbles:true}));old!==f.classList.contains('v180-mini')"))
        mobile=browser.new_context(viewport={'width':390,'height':844},is_mobile=True,has_touch=True,offline=True)
        mobile.route("http**://**/*",lambda r:r.abort())
        mobile.add_init_script("HTMLMediaElement.prototype.play = function(){ return Promise.resolve(); }; window.AudioContext = undefined; window.webkitAudioContext = undefined;")
        phone=mobile.new_page(); phone.on('pageerror',lambda e:errors.append(str(e)))
        phone.goto(HTML.as_uri(),wait_until='domcontentloaded')
        phone.wait_for_selector('#welcomeModal.show')
        check('mobile independent dialog',phone.evaluate("document.activeElement.id==='askGuideNo'"))
        phone.keyboard.press('Tab')
        check('mobile modal Tab contained',phone.evaluate("document.getElementById('welcomeModal').contains(document.activeElement)"))
        phone.keyboard.press('Escape')
        for i in range(4):
            page.keyboard.press('Alt+s')
            phone.keyboard.press('Alt+s')
            check('desktop and phone independent open '+str(i),all(not v.locator('#v179Panel').evaluate("(n)=>n.hasAttribute('hidden')") for v in (page,phone)))
            phone.keyboard.press('Escape')
            page.keyboard.press('Escape')
            check('desktop and phone independent close '+str(i),all(v.locator('#v179Panel').evaluate("(n)=>n.hasAttribute('hidden') && document.getElementById('v179Fab').getAttribute('aria-expanded')==='false'") for v in (page,phone)))
        # Roving tab focus and panel relationships.
        page.locator('#nav-desk').focus()
        for key, tab in [('ArrowRight','ledger'),('End','archive'),('Home','desk'),('ArrowLeft','archive'),('Home','desk')]:
            page.keyboard.press(key)
            check('navigation roving '+key,page.evaluate("document.activeElement.id==='nav-"+tab+"' && document.activeElement.tabIndex===0 && document.querySelectorAll('#navTabs [role=tab][tabindex=\"0\"]').length===1"))
        page.locator('#topHelpBtn').click()
        page.locator('#gb-tab-start').focus()
        for key,tab in [('ArrowRight','tour'),('End','faq'),('Home','start')]:
            page.keyboard.press(key)
            check('guide roving '+key,page.evaluate("document.activeElement.id==='gb-tab-"+tab+"' && document.getElementById(document.activeElement.getAttribute('aria-controls')).classList.contains('active') && document.querySelectorAll('#gbTabs [role=tab][tabindex=\"0\"]').length===1"))
        page.keyboard.press('Escape')
        page.keyboard.press('Alt+s')
        page.locator('#v179Tabs [role=tab]').first.focus()
        for key in ['End','Home','ArrowRight','ArrowLeft']:
            page.keyboard.press(key)
            check('score roving '+key,page.evaluate("document.activeElement.getAttribute('aria-selected')==='true' && document.activeElement.tabIndex===0 && document.querySelectorAll('#v179Tabs [role=tab][tabindex=\"0\"]').length===1 && document.getElementById('v179Body').getAttribute('aria-labelledby')===document.activeElement.id"))
        page.keyboard.press('Escape')
        check('codex filter group semantics',page.locator('.codex-tabs').get_attribute('role')=='group')
        check('station parent accessible grouping',page.locator('#farmStage').get_attribute('role')=='group')
        check('station aria state mirrors visible state',page.evaluate("Array.from(document.querySelectorAll('#farmStage .station[data-key]')).every(s=>s.getAttribute('aria-pressed')===String(s.classList.contains('on')))"))
        # Drag the ordinary score FAB without activating the button.
        fab=page.locator('#v179Fab');box=fab.bounding_box()
        page.mouse.move(box['x']+box['width']/2,box['y']+box['height']/2)
        page.mouse.down();page.mouse.move(box['x']-100,box['y']-85,steps=5);page.mouse.up()
        after=fab.bounding_box()
        check('score fab drag changes actual rendered position',abs(after['x']-box['x'])>30 and abs(after['y']-box['y'])>30)
        page.wait_for_timeout(850)
        check('score fab drag stays in position',abs(fab.bounding_box()['x']-after['x'])<2 and abs(fab.bounding_box()['y']-after['y'])<2)
        # Lost mouseup from ordinary panorama: synthesize browser blur, check cleanup.
        page.evaluate("document.body.dispatchEvent(new MouseEvent('mousedown',{bubbles:true,button:0,buttons:1,clientX:400,clientY:250}));document.body.dispatchEvent(new MouseEvent('mousemove',{bubbles:true,buttons:1,clientX:450,clientY:250}));")
        check('panorama drag started',page.evaluate("document.body.classList.contains('is-pano-dragging')"))
        page.evaluate("window.dispatchEvent(new Event('blur'))")
        check('panorama blur ends drag',page.evaluate("!document.body.classList.contains('is-pano-dragging')"))
        # DAG pointer cancellation on the non-switch prompt node.
        page.keyboard.press('2')
        dag=page.locator('#dagNodes .dag-node').first
        dag.scroll_into_view_if_needed()
        before=dag.get_attribute('transform');box=dag.bounding_box()
        page.mouse.move(box['x']+box['width']/2,box['y']+box['height']/2)
        page.mouse.down();page.mouse.move(box['x']+box['width']/2+25,box['y']+box['height']/2+25,steps=4)
        check('dag ordinary drag moves node',dag.get_attribute('transform')!=before)
        # Release actual pointer capture to exercise the browser's lostpointercapture.
        dag.evaluate("(n)=>{for(let id=1;id<=5;id++)if(n.hasPointerCapture(id))n.releasePointerCapture(id)}")
        page.mouse.move(box['x']+box['width']/2+50,box['y']+box['height']/2+35,steps=2)
        check('dag lost capture rolls back position',dag.get_attribute('transform')==before)
        page.mouse.up()
        check('dag cancelled drag ignores subsequent pointerup',dag.get_attribute('transform')==before)
        page.keyboard.press('1')
        # Mobile drawer click/keyboard both open and separate close returns to peek.
        phone.keyboard.press('2')
        phone.keyboard.press('Escape')
        check('mobile drawer closed state',phone.locator('#mobSheetBar').get_attribute('aria-expanded')=='false')
        phone.locator('#mobSheetBar').focus()
        phone.keyboard.press('Enter')
        check('mobile drawer opens from keyboard',phone.locator('#mobSheetBar').get_attribute('aria-expanded')=='true')
        phone.keyboard.press('Escape')
        phone.locator('#mobSheetBar').click()
        check('mobile drawer opens from pointer',phone.locator('#mobSheetBar').get_attribute('aria-expanded')=='true')
        phone.keyboard.press('Escape')
        phone.set_viewport_size({'width':844,'height':390})
        phone.wait_for_timeout(300)
        check('score fab remains onscreen after landscape resize',phone.locator('#v179Fab').evaluate("(n)=>{let r=n.getBoundingClientRect();return r.left>=0&&r.top>=0&&r.right<=innerWidth&&r.bottom<=innerHeight}"))
        phone.set_viewport_size({'width':390,'height':844})
        phone.wait_for_timeout(300)
        check('score fab remains onscreen after portrait resize',phone.locator('#v179Fab').evaluate("(n)=>{let r=n.getBoundingClientRect();return r.left>=0&&r.top>=0&&r.right<=innerWidth&&r.bottom<=innerHeight}"))
        # Count synthetic events without causing a real runtime failure.
        check('ordinary error accounting',page.evaluate("(()=>{let start=window.__v180Err;window.dispatchEvent(new ErrorEvent('error',{message:'test event'}));window.dispatchEvent(new Event('unhandledrejection'));return window.__v180Err===start+2})()"))
        # Ecology is an ordinary view, and "go to evaluation" must only navigate/focus.
        for vp,label in [(page,'desktop'),(phone,'phone')]:
            for i in range(3):
                vp.keyboard.press('Alt+w')
                check('ecology view selected '+label+' '+str(i),vp.evaluate("document.querySelector('#v179Tabs [aria-selected=true]').id==='v181TabBtn' && document.getElementById('v179Body').getAttribute('aria-labelledby')==='v181TabBtn'"))
                vp.keyboard.press('Escape')
                vp.keyboard.press('Alt+s')
                check('ecology survives close and reopen '+label+' '+str(i),vp.evaluate("document.querySelector('#v179Tabs [aria-selected=true]').id==='v181TabBtn' && !!document.getElementById('v181GoRun')"))
                vp.locator('#v181GoRun').click()
                check('ecology go to desk synchronizes close state '+label+' '+str(i),vp.evaluate("document.getElementById('v179Panel').hasAttribute('hidden') && document.getElementById('v179Fab').getAttribute('aria-expanded')==='false' && document.activeElement.id==='runBtn'"))
        mobile.close()
        # Isolated tutorial geometry and overlay hit-testing, no gameplay actions.
        for width,height,touch in [(1280,900,False),(390,844,True),(320,568,True),(844,390,False),(1024,720,False)]:
            tourctx=browser.new_context(viewport={'width':width,'height':height},is_mobile=touch,has_touch=touch,device_scale_factor=1.25 if width==1024 else 1,offline=True)
            tourctx.route("http**://**/*",lambda r:r.abort())
            tourctx.add_init_script("HTMLMediaElement.prototype.play = function(){ return Promise.resolve(); }; window.AudioContext = undefined; window.webkitAudioContext = undefined;")
            tp=tourctx.new_page();tp.on('pageerror',lambda e:errors.append(str(e)))
            tp.goto(HTML.as_uri(),wait_until='domcontentloaded')
            tp.wait_for_selector('#welcomeModal.show')
            viewport=f'{width}x{height}'
            check('welcome masks floating music control '+viewport,tp.evaluate("(()=>{let b=document.getElementById('bgmBtn'),r=b.getBoundingClientRect(),n=document.elementFromPoint(r.x+r.width/2,r.y+r.height/2);return n!==b&&!b.contains(n)&&document.querySelector('.modal-mask.show').contains(n)})()"))
            tp.locator('#askGuideYes').click()
            expected=['row-pin','row-perm','row-confirm','row-validator','runBtn','farmDiaryPanel','ledgerPanel','greenhousePanel','shippingBinPanel']
            def geometry(expected_target):
                return tp.evaluate("""id=>{let t=document.querySelector('.guide-spot'),g=document.getElementById('guideRing');if(!t||t.id!==id||!g.classList.contains('show'))return false;let r=t.getBoundingClientRect(),x=parseFloat(g.style.left),y=parseFloat(g.style.top),w=parseFloat(g.style.width),h=parseFloat(g.style.height);return x>=0&&y>=0&&x+w<=innerWidth+1&&y+h<=innerHeight+1&&w>0&&h>0&&r.right>x&&r.left<x+w&&r.bottom>y&&r.top<y+h}""",expected_target)
            for i,target in enumerate(expected):
                tp.wait_for_timeout(630)
                check('tutorial target intersects viewport and ring '+viewport+' '+target,geometry(target))
                if i<len(expected)-1:tp.locator('#guideNext').evaluate("(n)=>n.click()")
            # Previous and next in one event-loop burst; stale timers may not scroll old targets.
            tp.evaluate("document.getElementById('guidePrev').click();document.getElementById('guidePrev').click();document.getElementById('guideNext').click()")
            tp.wait_for_timeout(630)
            check('rapid previous-next stays on current target '+viewport,geometry('greenhousePanel'))
            if touch:
                tp.set_viewport_size({'width':height,'height':width})
                tp.wait_for_timeout(750)
                check('tutorial ring clipped after orientation change '+viewport,tp.evaluate("(()=>{let g=document.getElementById('guideRing');if(!g.classList.contains('show'))return true;return parseFloat(g.style.top)+parseFloat(g.style.height)<=innerHeight+1})()"))
            tp.keyboard.press('Escape')
            tp.wait_for_timeout(450)
            check('tutorial exit cancels pending placement '+viewport,tp.evaluate("!document.getElementById('guideRing').classList.contains('show')&&!document.getElementById('guideBackdrop').classList.contains('show')"))
            # Modal overlay must also cover the floating control after replay.
            tp.locator('#topHelpBtn').evaluate("(n)=>n.click()")
            tp.wait_for_selector('#guidebookModal.show')
            check('guidebook masks floating music control '+viewport,tp.evaluate("(()=>{let b=document.getElementById('bgmBtn'),r=b.getBoundingClientRect(),n=document.elementFromPoint(r.x+r.width/2,r.y+r.height/2);return n!==b&&!b.contains(n)&&document.querySelector('.modal-mask.show').contains(n)})()"))
            tp.keyboard.press('Escape')
            tourctx.close()
        print('PASS',len(results),results)
        print('PAGE_ERRORS',errors)
        assert not errors, errors
        ctx.close();browser.close()
if __name__=='__main__':main()
