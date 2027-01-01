from pathlib import Path
from playwright.sync_api import sync_playwright
import os, re, subprocess
ROOT=Path(__file__).resolve().parents[1]
HTML=Path(os.environ.get('APP_HTML',ROOT/'index.html')).resolve()
def syntax_check():
    s=HTML.read_text(encoding='utf-8')
    for i,script in enumerate(re.findall(r'<script(?:\s[^>]*)?>(.*?)</script\s*>',s,re.S|re.I)):
        # Exclude non-JavaScript script payloads.
        if not script.strip(): continue
        subprocess.run(['node','--check','-'],input=script.encode('utf8'),check=True,capture_output=True)
def main():
    syntax_check()
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH",r"C:\Program Files\Google\Chrome\Application\chrome.exe"),headless=True,args=['--mute-audio','--disable-background-networking','--disable-sync','--no-first-run'])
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
        mobile.close()
        print('PASS',len(results),results)
        print('PAGE_ERRORS',errors)
        assert not errors, errors
        ctx.close();browser.close()
if __name__=='__main__':main()
