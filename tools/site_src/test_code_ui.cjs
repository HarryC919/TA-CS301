#!/usr/bin/env node
// Browser regression checks. Requires Node 24 and local Chrome; no npm packages.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const os = require('node:os');
const {spawn} = require('node:child_process');
const {setTimeout: delay} = require('node:timers/promises');
const root = path.resolve(__dirname, '../..');

(async () => {
  const profile = fs.mkdtempSync(path.join(os.tmpdir(), 'cs301-ui-'));
  const chrome = spawn(process.env.CHROME || '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', [
    '--headless=new', '--no-sandbox', '--disable-gpu-sandbox', '--disable-gpu',
    '--remote-debugging-port=0', `--user-data-dir=${profile}`
  ], {stdio: 'ignore'});
  let socket;
  try {
    const active = path.join(profile, 'DevToolsActivePort');
    for (let i = 0; i < 100 && !fs.existsSync(active); i++) await delay(100);
    const [port, route] = fs.readFileSync(active, 'utf8').split('\n');
    socket = new WebSocket(`ws://127.0.0.1:${port}${route}`);
    await new Promise((resolve, reject) => {socket.onopen = resolve; socket.onerror = reject;});
    let sequence = 0;
    const pending = new Map();
    socket.onmessage = event => {
      const result = JSON.parse(event.data);
      if (pending.has(result.id)) {
        const {resolve, reject} = pending.get(result.id);
        pending.delete(result.id);
        result.error ? reject(result.error) : resolve(result.result);
      }
    };
    function send(method, params = {}, sessionId) {
      return new Promise((resolve, reject) => {
        const id = ++sequence;
        const timer = setTimeout(() => {pending.delete(id); reject(new Error(`Timed out: ${method}`));}, 10000);
        pending.set(id, {resolve: value => {clearTimeout(timer); resolve(value);}, reject: e => {clearTimeout(timer); reject(e);}});
        socket.send(JSON.stringify({id, method, params, sessionId}));
      });
    }
    const {targetId} = await send('Target.createTarget', {url: 'about:blank'});
    const {sessionId} = await send('Target.attachToTarget', {targetId, flatten: true});
    const call = (method, params) => send(method, params, sessionId);
    async function evaluate(expression) {
      const result = await call('Runtime.evaluate', {expression, returnByValue: true, awaitPromise: true});
      if (result.exceptionDetails) throw new Error(result.exceptionDetails.exception?.description || result.exceptionDetails.text);
      return result.result.value;
    }
    async function ready(selector) {
      for (let i = 0; i < 100; i++) {
        if (await evaluate(`document.readyState === 'complete' && !!document.querySelector(${JSON.stringify(selector)})`)) return;
        await delay(50);
      }
      throw new Error(`Page not ready: ${selector}`);
    }
    await call('Emulation.setDeviceMetricsOverride', {width: 1440, height: 1200, deviceScaleFactor: 1, mobile: false});
    await call('Page.navigate', {url: 'file://' + path.join(root, 'site/recitation1.html')});
    await ready('#p1-stub-java');
    assert.equal(await evaluate('document.querySelectorAll("textarea.code-input").length'), 36, '36 editable starter panels');
    assert.equal(await evaluate('document.querySelectorAll("[data-editable] textarea").length'), 36);
    assert.equal(await evaluate('document.querySelectorAll("[id*=solution] textarea").length'), 0);
    assert.equal(await evaluate('document.querySelectorAll(".reset-btn").length'), 6);
    assert.ok(await evaluate('document.querySelector("#p1-stub-java .syntax-keyword") !== null'));
    console.log('PASS editor count, read-only answers, reset buttons, initial highlighting');
    assert.equal(await evaluate(`Array.from(document.querySelectorAll('.tab-panel')).every(panel => {
      var original=panel.querySelector('pre code');
      var input=panel.querySelector('textarea');
      return original && original.textContent.length>0 && (!input || input.value===original.textContent);
    })`),true,'highlighting preserves all 72 source blocks');
    for (const lang of ['c','cpp','cs','java','py','js']) {
      const sample = lang==='py' ? '# comment\nvalue = "text"\nif value: return 42\n'
        : '/* comment */\nif (true) { return "text"; } // end\n';
      await evaluate(`var field=document.querySelector('#p1-stub-${lang} textarea');field.value=${JSON.stringify(sample)};field.dispatchEvent(new Event('input'));`);
      assert.equal(await evaluate(`var preview=document.querySelector('#p1-stub-${lang} .code-preview');
        preview.querySelector('.syntax-keyword')!==null && preview.querySelector('.syntax-comment')!==null && preview.querySelector('.syntax-string')!==null`),true,`${lang} token colors`);
      assert.equal(await evaluate(`document.querySelector('#p1-stub-${lang} .code-preview code').textContent`),sample+' ');
      await evaluate(`document.querySelector('#p1-stub-${lang}').restoreCode()`);
    }
    console.log('PASS all six language highlighters preserve source text');


    await evaluate(`window.originalJava = document.querySelector('#p1-stub-java textarea').value;
      window.originalPython = document.querySelector('#p1-stub-py textarea').value;
      window.originalSecond = document.querySelector('#p2-stub-java textarea').value;
      var field = document.querySelector('#p1-stub-java textarea');field.focus();field.select();`);
    const draft = 'public class Demo {\n    // draft <img src=x onerror="window.injected=true">\n    String word = "hello";\n    int count = 42;\n}\n';
    await call('Input.insertText', {text: draft});
    assert.equal(await evaluate('document.querySelector("#p1-stub-java textarea").value'), draft);
    assert.equal(await evaluate('document.querySelector("#p1-stub-java .code-preview code").textContent'), draft + ' ');
    assert.ok(await evaluate('document.querySelector("#p1-stub-java .syntax-comment") !== null && document.querySelector("#p1-stub-java .syntax-string") !== null && document.querySelector("#p1-stub-java .syntax-number") !== null'));
    assert.equal(await evaluate('!!window.injected || !!document.querySelector("#p1-stub-java img")'), false);
    await evaluate(`document.querySelector('#p1-stub-java-tab').closest('.tabs').querySelector('[data-lang=py]').click()`);
    assert.equal(await evaluate('document.querySelector("#p1-stub-py textarea").value === originalPython'), true);
    await evaluate(`document.querySelector('#p2-stub-java-tab').click()`);
    assert.equal(await evaluate('document.querySelector("#p1-stub-java textarea").value'), draft);
    assert.equal(await evaluate('document.querySelector("#p2-stub-java textarea").value === originalSecond'), true);
    console.log('PASS real typing, escaping, live highlighting, isolated drafts, synced language switching');

    await evaluate(`Object.defineProperty(navigator, 'clipboard', {configurable:true, value:{writeText: text => {window.copiedText=text; return Promise.resolve();}}});
      document.querySelector('#p1-stub-java').closest('.tabs').querySelector('.copy-btn').click();`);
    assert.equal(await evaluate('window.copiedText'), draft.replace(/\s+$/, ''));
    await evaluate(`document.querySelector('#p1-stub-java').closest('.tabs').querySelector('.reset-btn').click()`);
    assert.equal(await evaluate('document.querySelector("#p1-stub-java textarea").value === originalJava'), true);
    await evaluate(`var field=document.querySelector('#p1-stub-java textarea');field.focus();field.setSelectionRange(0,0);`);
    await call('Input.dispatchKeyEvent', {type:'keyDown', key:'Tab', code:'Tab', windowsVirtualKeyCode:9});
    await call('Input.dispatchKeyEvent', {type:'keyUp', key:'Tab', code:'Tab', windowsVirtualKeyCode:9});
    assert.equal(await evaluate('document.querySelector("#p1-stub-java textarea").value.startsWith("    ")'), true);
    await call('Input.dispatchKeyEvent', {type:'keyDown', key:'Escape', code:'Escape', windowsVirtualKeyCode:27});
    await call('Input.dispatchKeyEvent', {type:'keyUp', key:'Escape', code:'Escape', windowsVirtualKeyCode:27});
    await call('Input.dispatchKeyEvent', {type:'keyDown', key:'Tab', code:'Tab', windowsVirtualKeyCode:9});
    await call('Input.dispatchKeyEvent', {type:'keyUp', key:'Tab', code:'Tab', windowsVirtualKeyCode:9});
    assert.equal(await evaluate('document.activeElement.matches("textarea")'), false, 'Escape then Tab exits the editor');
    console.log('PASS edited copy, reset, indentation, keyboard escape');

    await call('Page.reload');
    await ready('textarea.code-input');
    assert.equal(await evaluate('document.querySelector("#p1-stub-java textarea").value'), await evaluate('document.querySelector("#p1-stub-java pre:not(.code-preview) code").textContent'));
    assert.equal(await evaluate(`Object.keys(localStorage).some(key => !['cs301-week1-lang', 'cs301-theme'].includes(key)) || sessionStorage.length > 0`), false);
    console.log('PASS refresh restores templates; no draft storage');
    await evaluate(`var field=document.querySelector('#p1-stub-java textarea');
      field.value = Array.from({length:80}, (_, i) => '    int line' + i + ' = 123; //' + 'x'.repeat(200)).join('\\n');
      field.dispatchEvent(new Event('input'));field.scrollTop=300;field.scrollLeft=200;
      field.dispatchEvent(new Event('scroll'));`);
    assert.equal(await evaluate(`var field=document.querySelector('#p1-stub-java textarea');
      var preview=document.querySelector('#p1-stub-java .code-preview');
      field.scrollTop===preview.scrollTop && field.scrollLeft===preview.scrollLeft && field.scrollTop>0 && field.scrollLeft>0`),true);
    await evaluate(`document.querySelector('#p1-stub-java').closest('.tabs').querySelector('.reset-btn').click()`);
    console.log('PASS long-code horizontal and vertical scroll alignment');


    // Visual evidence for the editing state and the mobile layout.
    fs.mkdirSync(path.join(root, '.tmp'), {recursive:true});
    for (const width of [1440,390]) {
      await call('Emulation.setDeviceMetricsOverride', {width,height:1100,deviceScaleFactor:1,mobile:width===390});
      await evaluate(`document.documentElement.style.scrollBehavior='auto';document.querySelector('#p1-stub-java textarea').scrollIntoView({behavior:'instant',block:'center'})`);
      assert.equal(await evaluate('document.documentElement.scrollWidth <= innerWidth'), true, 'no page overflow');
      const {data} = await call('Page.captureScreenshot', {format:'png',captureBeyondViewport:false});
      fs.writeFileSync(path.join(root, `.tmp/code-editor-${width}.png`), Buffer.from(data,'base64'));
    }
    await call('Page.navigate', {url:'file://' + path.join(root,'site/recitation1.html')});
    await ready('.code-block .syntax-keyword');
    assert.equal(await evaluate('document.querySelectorAll("#notes textarea").length'),0);
    assert.equal(await evaluate('document.querySelectorAll(".code-block pre code .syntax-keyword").length > 4'),true);
    console.log('PASS notes highlighted and read-only; desktop/mobile screenshots saved');
    for (const width of [1440,390]) {
      await call('Emulation.setDeviceMetricsOverride', {width,height:1100,deviceScaleFactor:1,mobile:width===390});
      for (const name of ['index.html','intro.html',...Array.from({length:8},(_,n)=>`recitation${n}.html`)]) {
        await call('Page.navigate',{url:'file://' + path.join(root,'site',name)});
        await ready('.recitation-menu');
        assert.equal(await evaluate('document.querySelectorAll(".recitation-options a").length'),8);
        assert.equal(await evaluate('document.querySelector(".site-nav a.active").getAttribute("href")'),name);
        await evaluate('document.querySelector(".recitation-menu summary").focus()');
        await call('Input.dispatchKeyEvent',{type:'keyDown',key:'Enter',code:'Enter',text:'\r',windowsVirtualKeyCode:13});
        await call('Input.dispatchKeyEvent',{type:'keyUp',key:'Enter',code:'Enter',windowsVirtualKeyCode:13});
        assert.equal(await evaluate('document.querySelector(".recitation-menu").open'),true, name+" @"+width+" menu opened by keyboard; focus="+await evaluate('document.activeElement.outerHTML'));
        assert.equal(await evaluate('document.documentElement.scrollWidth<=innerWidth'),true);
        assert.equal(await evaluate('var rect=document.querySelector(".recitation-options").getBoundingClientRect();rect.left>=0 && rect.right<=innerWidth'),true,name+' @'+width+' bounds='+await evaluate('JSON.stringify({left:rect.left,right:rect.right,width:innerWidth})'));
        if (['index.html','recitation0.html','recitation1.html','recitation2.html','recitation3.html','recitation4.html','recitation5.html','recitation6.html','recitation7.html'].includes(name)) {
          const {data}=await call('Page.captureScreenshot',{format:'png',captureBeyondViewport:false});
          fs.writeFileSync(path.join(root,`.tmp/${name}-menu-${width}.png`),Buffer.from(data,'base64'));
        }
        await call('Input.dispatchKeyEvent',{type:'keyDown',key:'Escape',code:'Escape',windowsVirtualKeyCode:27});
        await call('Input.dispatchKeyEvent',{type:'keyUp',key:'Escape',code:'Escape',windowsVirtualKeyCode:27});
        assert.equal(await evaluate('document.querySelector(".recitation-menu").open'),false);
      }
    }
    await call('Page.navigate',{url:'file://' + path.join(root,'site/recitation1.html')});
    await ready('#p1-stub-java');
    await evaluate(`var field=document.querySelector('#p1-stub-java textarea');field.value='temporary navigation draft';field.dispatchEvent(new Event('input'));document.querySelector('a[href="#notes"]').click();`);
    assert.equal(await evaluate('document.querySelector("#p1-stub-java textarea").value'), 'temporary navigation draft');
    console.log('PASS all ten primary pages, keyboard dropdowns at two widths, and same-page draft preservation');

    await call('Page.navigate',{url:'file://' + path.join(root,'site/recitation0.html')});
    await ready('#uv');
    assert.ok(await evaluate('document.querySelectorAll(".code-block[data-language]").length > 10'), 'labeled setup code blocks');
    assert.equal(await evaluate('Array.from(document.querySelectorAll(".code-block[data-language]")).every(block => block.querySelector(".lang-tag") && block.querySelector(".copy-btn:not([hidden])"))'),true);
    assert.equal(await evaluate('document.querySelector("#uv [data-language=powershell] .syntax-comment") !== null'),true);
    assert.equal(await evaluate('document.querySelector("#uv [data-language=zsh] .syntax-function") !== null'),true);
    assert.equal(await evaluate('document.querySelector("#mise [data-language=bash] .syntax-function") !== null'),true);
    await evaluate(`Object.defineProperty(navigator,'clipboard',{configurable:true,value:{writeText:text=>{window.setupCopied=text;return Promise.resolve();}}});
      document.querySelector('#uv [data-language=powershell] .copy-btn').click();`);
    assert.equal(await evaluate('window.setupCopied'), await evaluate('document.querySelector("#uv [data-language=powershell] pre code").textContent.replace(/\\s+$/, "")'));
    assert.ok(await evaluate('window.setupCopied.includes("#") && !window.setupCopied.includes("<span")'));
    assert.equal(await evaluate('document.querySelector("#create-folder").textContent.includes("mkdir") && !document.querySelector("#create-folder").textContent.includes("uv venv")'),true);
    for (const width of [1440,390]) {
      await call('Emulation.setDeviceMetricsOverride',{width,height:1200,deviceScaleFactor:1,mobile:width===390});
      for (const anchor of ['uv','create-folder']) {
        await evaluate(`document.getElementById('${anchor}').scrollIntoView({behavior:'instant',block:'start'})`);
        assert.equal(await evaluate('document.documentElement.scrollWidth<=innerWidth'),true);
        const {data}=await call('Page.captureScreenshot',{format:'png',captureBeyondViewport:false});
        fs.writeFileSync(path.join(root,`.tmp/rec0-shell-${anchor}-${width}.png`),Buffer.from(data,'base64'));
      }
    }
    console.log('PASS shell labels/highlighting, literal command/comment copy, separate folder step, desktop/mobile layout');

    await evaluate('localStorage.removeItem("cs301-week1-lang")');
    await call('Page.navigate', {url:'file://' + path.join(root,'site/recitation2.html')});
    await ready('#r2-p3-stub-java textarea');
    assert.equal(await evaluate('document.querySelectorAll("textarea.code-input").length'),6);
    assert.equal(await evaluate('document.querySelectorAll("[id*=solution] textarea").length'),0);
    assert.equal(await evaluate('Array.from(document.querySelectorAll(".tab-btn[aria-selected=true]")).every(b=>b.dataset.lang==="java")'),true);
    assert.equal(await evaluate('document.querySelectorAll("details[data-kind=answer][open]").length'),0);
    for (const lang of ['c','cpp','cs','java','py','js']) {
      await evaluate(`document.querySelector('#r2-p3-stub-${lang}-tab').click()`);
      assert.equal(await evaluate(`document.querySelector('#r2-p3-stub-${lang}').hidden || document.querySelector('#r2-p3-solution-${lang}').hidden`),false);
    }
    await evaluate(`document.querySelector('#r2-p3-stub-java-tab').click();var field=document.querySelector('#r2-p3-stub-java textarea');field.value='// temporary <draft> & text';field.dispatchEvent(new Event('input'));document.querySelector('a[href="#notes"]').click();`);
    assert.equal(await evaluate('document.querySelector("#r2-p3-stub-java textarea").value'),'// temporary <draft> & text');
    await evaluate(`Object.defineProperty(navigator,'clipboard',{configurable:true,value:{writeText:text=>{window.mergeCopied=text;return Promise.resolve();}}});document.querySelector('#r2-p3-stub-java').closest('.tabs').querySelector('.copy-btn').click();`);
    assert.equal(await evaluate('window.mergeCopied'),'// temporary <draft> & text');
    await call('Page.reload');
    await ready('#r2-p3-stub-java textarea');
    assert.equal(await evaluate('document.querySelector("#r2-p3-stub-java textarea").value.includes("UnsupportedOperationException")'),true);
    for (const width of [1440,390]) {
      await call('Emulation.setDeviceMetricsOverride',{width,height:1100,deviceScaleFactor:1,mobile:width===390});
      for (const anchor of ['top','notation','divide-conquer','exercise-1','exercise-2','exercise-3','optional-practice','notebooks']) {
        await evaluate(`document.documentElement.style.scrollBehavior='auto';document.getElementById('${anchor}').scrollIntoView({behavior:'instant',block:'start'})`);
        assert.equal(await evaluate('document.documentElement.scrollWidth<=innerWidth'),true,`Recitation 2 ${anchor} @${width}`);
        const {data}=await call('Page.captureScreenshot',{format:'png',captureBeyondViewport:false});
        fs.writeFileSync(path.join(root,`.tmp/rec2-${anchor}-${width}.png`),Buffer.from(data,'base64'));
      }
    }
    for (const width of [1440,390]) {
      await call('Emulation.setDeviceMetricsOverride',{width,height:1100,deviceScaleFactor:1,mobile:width===390});
      for (const kind of ['stub','solution']) {
        await evaluate(`var panel=document.querySelector('#r2-p3-${kind}-java');var details=panel.closest('details');if(details) details.open=true;panel.closest('.tabs').scrollIntoView({behavior:'instant',block:'start'});`);
        assert.equal(await evaluate('document.documentElement.scrollWidth<=innerWidth'),true);
        const {data}=await call('Page.captureScreenshot',{format:'png',captureBeyondViewport:false});
        fs.writeFileSync(path.join(root,`.tmp/rec2-code-${kind}-${width}.png`),Buffer.from(data,'base64'));
      }
    }
    console.log('PASS Recitation 2 six-language drafts/copy/reload, collapsed answers, downloads, desktop/mobile layout');

    await evaluate('localStorage.removeItem("cs301-week1-lang")');
    await call('Page.navigate', {url:'file://' + path.join(root,'site/recitation3.html')});
    await ready('#r3-lcs-stub-java textarea');
    assert.equal(await evaluate('document.querySelectorAll("textarea.code-input").length'),12);
    assert.equal(await evaluate('document.querySelectorAll("[id*=solution] textarea").length'),0);
    assert.equal(await evaluate('Array.from(document.querySelectorAll(".tab-btn[aria-selected=true]")).every(b=>b.dataset.lang==="java")'),true);
    assert.equal(await evaluate('document.querySelectorAll("details[data-kind=answer][open]").length'),0);
    for (const lang of ['c','cpp','cs','java','py','js']) {
      await evaluate(`document.querySelector('#r3-lcs-stub-${lang}-tab').click()`);
      for (const group of ['lcs-stub','lcs-solution','huffman-stub','huffman-solution'])
        assert.equal(await evaluate(`document.querySelector('#r3-${group}-${lang}').hidden`),false,`Recitation 3 ${group} follows ${lang}`);
    }
    await evaluate(`document.querySelector('#r3-huffman-stub-java-tab').click();var field=document.querySelector('#r3-lcs-stub-java textarea');field.value='// temporary <lcs> & draft';field.dispatchEvent(new Event('input'));document.querySelector('a[href="#extra"]').click();`);
    assert.equal(await evaluate('document.querySelector("#r3-lcs-stub-java textarea").value'),'// temporary <lcs> & draft');
    await evaluate(`Object.defineProperty(navigator,'clipboard',{configurable:true,value:{writeText:text=>{window.lcsCopied=text;return Promise.resolve();}}});document.querySelector('#r3-lcs-stub-java').closest('.tabs').querySelector('.copy-btn').click();`);
    assert.equal(await evaluate('window.lcsCopied'),'// temporary <lcs> & draft');
    await evaluate(`document.querySelector('#r3-lcs-stub-java').closest('.tabs').querySelector('.reset-btn').click()`);
    assert.equal(await evaluate('document.querySelector("#r3-lcs-stub-java textarea").value.includes("UnsupportedOperationException")'),true,'Recitation 3 reset restores the LCS template');
    await evaluate(`var field=document.querySelector('#r3-lcs-stub-java textarea');field.value='// draft before reload';field.dispatchEvent(new Event('input'));`);
    await call('Page.reload');
    await ready('#r3-lcs-stub-java textarea');
    assert.equal(await evaluate('document.querySelector("#r3-lcs-stub-java textarea").value.includes("UnsupportedOperationException")'),true);
    assert.equal(await evaluate('document.querySelector("#r3-huffman-stub-java textarea").value.includes("PriorityQueue")'),true);
    for (const width of [1440,390]) {
      await call('Emulation.setDeviceMetricsOverride',{width,height:1100,deviceScaleFactor:1,mobile:width===390});
      for (const anchor of ['top','dp-review','greedy-review','exercise-1','exercise-2','exercise-2-code','discussion','extra','extra-build','notebooks']) {
        await evaluate(`document.documentElement.style.scrollBehavior='auto';document.getElementById('${anchor}').scrollIntoView({behavior:'instant',block:'start'})`);
        assert.equal(await evaluate('document.documentElement.scrollWidth<=innerWidth'),true,`Recitation 3 ${anchor} @${width}`);
        const {data}=await call('Page.captureScreenshot',{format:'png',captureBeyondViewport:false});
        fs.writeFileSync(path.join(root,`.tmp/rec3-${anchor}-${width}.png`),Buffer.from(data,'base64'));
      }
      for (const group of ['lcs-solution','huffman-solution']) {
        await evaluate(`var panel=document.querySelector('#r3-${group}-java');panel.closest('details').open=true;panel.closest('.tabs').scrollIntoView({behavior:'instant',block:'start'});`);
        assert.equal(await evaluate('document.documentElement.scrollWidth<=innerWidth'),true);
        const {data}=await call('Page.captureScreenshot',{format:'png',captureBeyondViewport:false});
        fs.writeFileSync(path.join(root,`.tmp/rec3-code-${group}-${width}.png`),Buffer.from(data,'base64'));
      }
    }
    console.log('PASS Recitation 3 synchronized LCS/Huffman tabs, drafts/copy/reload, collapsed answers, desktop/mobile layout');

    await evaluate('localStorage.removeItem("cs301-week1-lang")');
    await call('Page.navigate', {url:'file://' + path.join(root,'site/recitation4.html')});
    await ready('#r4-stops-stub-java textarea');
    assert.equal(await evaluate('document.querySelectorAll("textarea.code-input").length'),12);
    assert.equal(await evaluate('document.querySelectorAll("[id*=solution] textarea").length'),0);
    assert.equal(await evaluate('Array.from(document.querySelectorAll(".tab-btn[aria-selected=true]")).every(b=>b.dataset.lang==="java")'),true);
    assert.equal(await evaluate('document.querySelectorAll("details[data-kind=answer][open]").length'),0);
    assert.equal(await evaluate('document.querySelectorAll(".graph-figure svg").length'),3);
    for (const lang of ['c','cpp','cs','java','py','js']) {
      await evaluate(`document.querySelector('#r4-stops-stub-${lang}-tab').click()`);
      for (const group of ['stops-stub','stops-solution','floyd-stub','floyd-solution'])
        assert.equal(await evaluate(`document.querySelector('#r4-${group}-${lang}').hidden`),false,`Recitation 4 ${group} follows ${lang}`);
    }
    await evaluate(`document.querySelector('#r4-floyd-stub-java-tab').click();var field=document.querySelector('#r4-stops-stub-java textarea');field.value='// temporary <stops> & draft';field.dispatchEvent(new Event('input'));document.querySelector('a[href="#extra"]').click();`);
    assert.equal(await evaluate('document.querySelector("#r4-stops-stub-java textarea").value'),'// temporary <stops> & draft');
    await evaluate(`Object.defineProperty(navigator,'clipboard',{configurable:true,value:{writeText:text=>{window.stopsCopied=text;return Promise.resolve();}}});document.querySelector('#r4-stops-stub-java').closest('.tabs').querySelector('.copy-btn').click();`);
    assert.equal(await evaluate('window.stopsCopied'),'// temporary <stops> & draft');
    await evaluate(`document.querySelector('#r4-stops-stub-java').closest('.tabs').querySelector('.reset-btn').click()`);
    assert.equal(await evaluate('document.querySelector("#r4-stops-stub-java textarea").value.includes("UnsupportedOperationException")'),true,'Recitation 4 reset restores the cheapest-route template');
    await evaluate(`var field=document.querySelector('#r4-stops-stub-java textarea');field.value='// draft before reload';field.dispatchEvent(new Event('input'));`);
    await call('Page.reload');
    await ready('#r4-stops-stub-java textarea');
    assert.equal(await evaluate('document.querySelector("#r4-stops-stub-java textarea").value.includes("UnsupportedOperationException")'),true);
    assert.equal(await evaluate('document.querySelector("#r4-floyd-stub-java textarea").value.includes("INF = 1_000_000_000")'),true);
    for (const width of [1440,390]) {
      await call('Emulation.setDeviceMetricsOverride',{width,height:1100,deviceScaleFactor:1,mobile:width===390});
      for (const anchor of ['top','search-review','mst-review','sp-review','exercise-1','exercise-2','exercise-3','optional-practice','discussion','extra','extra-build','notebooks']) {
        await evaluate(`document.documentElement.style.scrollBehavior='auto';document.getElementById('${anchor}').scrollIntoView({behavior:'instant',block:'start'})`);
        assert.equal(await evaluate('document.documentElement.scrollWidth<=innerWidth'),true,`Recitation 4 ${anchor} @${width}`);
        const {data}=await call('Page.captureScreenshot',{format:'png',captureBeyondViewport:false});
        fs.writeFileSync(path.join(root,`.tmp/rec4-${anchor}-${width}.png`),Buffer.from(data,'base64'));
      }
      for (const group of ['stops-solution','floyd-solution']) {
        await evaluate(`var panel=document.querySelector('#r4-${group}-java');panel.closest('details').open=true;panel.closest('.tabs').scrollIntoView({behavior:'instant',block:'start'});`);
        assert.equal(await evaluate('document.documentElement.scrollWidth<=innerWidth'),true);
        const {data}=await call('Page.captureScreenshot',{format:'png',captureBeyondViewport:false});
        fs.writeFileSync(path.join(root,`.tmp/rec4-code-${group}-${width}.png`),Buffer.from(data,'base64'));
      }
    }
    console.log('PASS Recitation 4 synchronized cheapest-route/Floyd–Warshall tabs, drafts/copy/reload, collapsed answers, figures, desktop/mobile layout');

    await call('Page.navigate', {url:'file://' + path.join(root,'site/index.html')});
    await ready('.week-list');
    assert.equal(await evaluate('Array.from(document.querySelectorAll(".week-row.available .week-links a")).map(a=>a.getAttribute("href")).join()'),
      ['0','1','2','3','4','5','6','7'].map(n=>`recitation${n}.html`).join(),'Home directory links Recitations 0–7');
    assert.equal(await evaluate('document.querySelectorAll(".week-row.reserved").length'),0,'no recitation is left as a placeholder');
    assert.equal(await evaluate('!!document.querySelector(".week-row.available a[href=\'recitation7.html\']")'),true,'Recitation 7 is available');
    await evaluate('localStorage.removeItem("cs301-week1-lang")');
    await call('Page.navigate', {url:'file://' + path.join(root,'site/recitation5.html')});
    await ready('#r5-hashtable-stub-java textarea');
    assert.equal(await evaluate('document.querySelectorAll("textarea.code-input").length'),6);
    assert.equal(await evaluate('document.querySelectorAll("[id*=solution] textarea").length'),0);
    assert.equal(await evaluate('Array.from(document.querySelectorAll(".tab-btn[aria-selected=true]")).every(b=>b.dataset.lang==="java")'),true);
    assert.equal(await evaluate('document.querySelectorAll("details[data-kind=answer][open]").length'),0);
    assert.equal(await evaluate('document.querySelectorAll(".graph-figure svg").length'),1);
    for (const lang of ['c','cpp','cs','java','py','js']) {
      await evaluate(`document.querySelector('#r5-hashtable-stub-${lang}-tab').click()`);
      for (const group of ['hashtable-stub','hashtable-solution'])
        assert.equal(await evaluate(`document.querySelector('#r5-${group}-${lang}').hidden`),false,`Recitation 5 ${group} follows ${lang}`);
      assert.equal(await evaluate(`document.querySelector('tr[data-sig-lang="${lang}"]') !== null`),true);
    }
    await evaluate(`document.querySelector('#r5-hashtable-stub-java-tab').click();var field=document.querySelector('#r5-hashtable-stub-java textarea');field.value='// temporary <table> & draft';field.dispatchEvent(new Event('input'));document.querySelector('a[href="#extra"]').click();`);
    assert.equal(await evaluate('document.querySelector("#r5-hashtable-stub-java textarea").value'),'// temporary <table> & draft');
    await evaluate(`Object.defineProperty(navigator,'clipboard',{configurable:true,value:{writeText:text=>{window.tableCopied=text;return Promise.resolve();}}});document.querySelector('#r5-hashtable-stub-java').closest('.tabs').querySelector('.copy-btn').click();`);
    assert.equal(await evaluate('window.tableCopied'),'// temporary <table> & draft');
    await evaluate(`document.querySelector('#r5-hashtable-stub-java').closest('.tabs').querySelector('.reset-btn').click()`);
    assert.equal(await evaluate('document.querySelector("#r5-hashtable-stub-java textarea").value.includes("UnsupportedOperationException")'),true,'Recitation 5 reset restores the hash-table template');
    await evaluate(`var field=document.querySelector('#r5-hashtable-stub-java textarea');field.value='// draft before reload';field.dispatchEvent(new Event('input'));`);
    await call('Page.reload');
    await ready('#r5-hashtable-stub-java textarea');
    assert.equal(await evaluate('document.querySelector("#r5-hashtable-stub-java textarea").value.includes("UnsupportedOperationException")'),true);
    for (const width of [1440,390]) {
      await call('Emulation.setDeviceMetricsOverride',{width,height:1100,deviceScaleFactor:1,mobile:width===390});
      for (const anchor of ['top','hash-review','ra-review','exercise-1','exercise-2','optional-practice','discussion','extra','notebooks']) {
        await evaluate(`document.documentElement.style.scrollBehavior='auto';document.getElementById('${anchor}').scrollIntoView({behavior:'instant',block:'start'})`);
        assert.equal(await evaluate('document.documentElement.scrollWidth<=innerWidth'),true,`Recitation 5 ${anchor} @${width}`);
        const {data}=await call('Page.captureScreenshot',{format:'png',captureBeyondViewport:false});
        fs.writeFileSync(path.join(root,`.tmp/rec5-${anchor}-${width}.png`),Buffer.from(data,'base64'));
      }
      for (const target of ['#r5-hashtable-solution-java','.sig-table','.graph-figure']) {
        await evaluate(`var el=document.querySelector('${target}');var d=el.closest('details');if(d)d.open=true;(el.closest('.tabs')||el).scrollIntoView({behavior:'instant',block:'start'});`);
        assert.equal(await evaluate('document.documentElement.scrollWidth<=innerWidth'),true,`Recitation 5 ${target} @${width}`);
        const {data}=await call('Page.captureScreenshot',{format:'png',captureBeyondViewport:false});
        fs.writeFileSync(path.join(root,`.tmp/rec5-detail-${target.replace(/[^a-z0-9]+/gi,'')}-${width}.png`),Buffer.from(data,'base64'));
      }
    }
    console.log('PASS Recitation 5 Home availability, synchronized hash-table tabs, drafts/copy/reload, collapsed answers, figure, desktop/mobile layout');

    await call('Emulation.setDeviceMetricsOverride',{width:1440,height:1100,deviceScaleFactor:1,mobile:false});
    await evaluate('localStorage.setItem("cs301-week1-lang","py")');
    await call('Page.navigate', {url:'file://' + path.join(root,'site/recitation6.html')});
    await ready('#r6-q1-stub-sql textarea');
    assert.equal(await evaluate('document.querySelectorAll("textarea.code-input").length'),15,'one editor per SQL task');
    assert.equal(await evaluate('document.querySelectorAll(".tab-btn").length'),0,'SQL editors have no language tabs');
    assert.equal(await evaluate('Array.from(document.querySelectorAll(".sql-editor .tab-panel")).every(p=>!p.hidden)'),true,'SQL panels stay visible whatever language is stored');
    assert.equal(await evaluate('document.querySelectorAll("details[open]").length'),0,'hints, answers, and the seed start collapsed');
    assert.equal(await evaluate('document.querySelector("#r6-q5-stub-sql .code-preview .syntax-comment") !== null && document.querySelector(".code-block[data-language=sql] .syntax-keyword").textContent'),'WITH','SQL comments and keywords are highlighted');
    assert.equal(await evaluate('Array.from(document.querySelectorAll(".code-block[data-language=sql] .syntax-string")).some(s=>s.textContent==="\'CS\'")'),true,'SQL strings are highlighted');
    await evaluate(`var field=document.querySelector('#r6-q1-stub-sql textarea');field.value="SELECT title FROM Course WHERE dept <> 'CS' -- <draft> & more";field.dispatchEvent(new Event('input'));document.querySelector('a[href="#exercise-4"]').click();`);
    assert.equal(await evaluate('document.querySelector("#r6-q1-stub-sql textarea").value'),"SELECT title FROM Course WHERE dept <> 'CS' -- <draft> & more");
    await evaluate(`Object.defineProperty(navigator,'clipboard',{configurable:true,value:{writeText:text=>{window.sqlCopied=text;return Promise.resolve();}}});document.querySelector('#r6-q1-stub-sql').closest('.tabs').querySelector('.copy-btn').click();`);
    assert.equal(await evaluate('window.sqlCopied'),"SELECT title FROM Course WHERE dept <> 'CS' -- <draft> & more");
    await evaluate(`document.querySelector('#r6-q1-stub-sql').closest('.tabs').querySelector('.reset-btn').click()`);
    assert.equal(await evaluate('document.querySelector("#r6-q1-stub-sql textarea").value.startsWith("-- Q1.")'),true,'reset restores the SQL starter');
    await evaluate(`var field=document.querySelector('#r6-d1-stub-sql textarea');field.value='-- draft before reload';field.dispatchEvent(new Event('input'));`);
    await call('Page.reload');
    await ready('#r6-d1-stub-sql textarea');
    assert.equal(await evaluate('document.querySelector("#r6-d1-stub-sql textarea").value.includes("grade = NULL")'),true,'reload restores the buggy starter');
    assert.equal(await evaluate('localStorage.getItem("cs301-week1-lang")'),'py','the SQL page leaves the stored language alone');
    for (const width of [1440,390]) {
      await call('Emulation.setDeviceMetricsOverride',{width,height:1100,deviceScaleFactor:1,mobile:width===390});
      for (const anchor of ['top','ra-review','sql-review','database','exercise-1','exercise-2','exercise-3','exercise-4','optional-practice','discussion','notebooks']) {
        await evaluate(`document.documentElement.style.scrollBehavior='auto';document.getElementById('${anchor}').scrollIntoView({behavior:'instant',block:'start'})`);
        assert.equal(await evaluate('document.documentElement.scrollWidth<=innerWidth'),true,`Recitation 6 ${anchor} @${width}`);
        const {data}=await call('Page.captureScreenshot',{format:'png',captureBeyondViewport:false});
        fs.writeFileSync(path.join(root,`.tmp/rec6-${anchor}-${width}.png`),Buffer.from(data,'base64'));
      }
      await evaluate(`document.querySelectorAll('#exercise-3 details[data-kind=answer], #database details').forEach(d=>d.open=true);document.querySelector('#exercise-3 details[data-kind=answer]').scrollIntoView({behavior:'instant',block:'start'})`);
      assert.equal(await evaluate('document.documentElement.scrollWidth<=innerWidth'),true,`Recitation 6 open answers @${width}`);
      const {data}=await call('Page.captureScreenshot',{format:'png',captureBeyondViewport:false});
      fs.writeFileSync(path.join(root,`.tmp/rec6-answer-q-${width}.png`),Buffer.from(data,'base64'));
      await evaluate('document.querySelectorAll("details[open]").forEach(d=>d.open=false)');
    }
    await evaluate('localStorage.removeItem("cs301-week1-lang")');
    console.log('PASS Recitation 6 Home availability, 15 SQL editors, highlighting, drafts/copy/reset/reload, stored language untouched, collapsed answers, desktop/mobile layout');

    await call('Emulation.setDeviceMetricsOverride',{width:1440,height:1100,deviceScaleFactor:1,mobile:false});
    await evaluate('localStorage.setItem("cs301-week1-lang","py")');
    await call('Page.navigate', {url:'file://' + path.join(root,'site/recitation7.html')});
    await ready('#r7-advisor-stub-sql textarea');
    assert.equal(await evaluate('document.querySelectorAll("textarea.code-input").length'),4,'one editor per SQL task');
    assert.equal(await evaluate('document.querySelectorAll(".tab-btn").length'),0,'SQL editors have no language tabs');
    assert.equal(await evaluate('Array.from(document.querySelectorAll(".sql-editor .tab-panel")).every(p=>!p.hidden)'),true,'SQL panels stay visible whatever language is stored');
    assert.equal(await evaluate('document.querySelectorAll("details[open]").length'),0,'hints, answers, and the seed start collapsed');
    assert.equal(await evaluate('document.querySelectorAll(".graph-figure svg").length'),2,'the E-R diagram and the S1 precedence graph');
    assert.equal(await evaluate('document.querySelector("#r7-tx-commit-stub-sql .code-preview .syntax-comment") !== null && document.querySelector(".code-block[data-language=text] .lang-tag").textContent'),'Text · S1 under two-phase locking','SQL comments are highlighted and the lock schedule is labeled as text');
    assert.equal(await evaluate('Array.from(document.querySelectorAll(".code-block[data-language=sql] .lang-tag")).map(tag=>tag.textContent).join(" | ")'),'SQL · practice database (seed.sql) | SQL · Exercise 1 · CREATE TABLE Advisor · reference | SQL · Exercise 1 · Fix StudentPhone · reference | SQL · the demonstration, step by step | SQL · Exercise 2 · part 1 · reference | SQL · Exercise 2 · part 2 · reference | SQL · the second demonstration, step by step | SQL · Optional 1 · Prereq · reference','the seed, both demonstration listings, and every reference are labeled as SQL');
    assert.equal(await evaluate('["CREATE","PRIMARY","REFERENCES","BEGIN","COMMIT","ROLLBACK"].every(word=>Array.from(document.querySelectorAll(".code-block[data-language=sql] .syntax-keyword")).some(s=>s.textContent===word))'),true,'SQL keywords, including the transaction statements, are highlighted');
    assert.equal(await evaluate('Array.from(document.querySelectorAll(".code-block[data-language=sql] .syntax-string")).some(s=>s.textContent==="\'A\'")'),true,'SQL strings are highlighted');
    await evaluate(`var field=document.querySelector('#r7-advisor-stub-sql textarea');field.value="CREATE TABLE Advisor ( -- <draft> & more";field.dispatchEvent(new Event('input'));document.querySelector('a[href="#exercise-3"]').click();`);
    assert.equal(await evaluate('document.querySelector("#r7-advisor-stub-sql textarea").value'),"CREATE TABLE Advisor ( -- <draft> & more");
    await evaluate(`Object.defineProperty(navigator,'clipboard',{configurable:true,value:{writeText:text=>{window.sqlCopied=text;return Promise.resolve();}}});document.querySelector('#r7-advisor-stub-sql').closest('.tabs').querySelector('.copy-btn').click();`);
    assert.equal(await evaluate('window.sqlCopied'),"CREATE TABLE Advisor ( -- <draft> & more");
    await evaluate(`document.querySelector('#r7-advisor-stub-sql').closest('.tabs').querySelector('.reset-btn').click();`);
    assert.equal(await evaluate('document.querySelector("#r7-advisor-stub-sql textarea").value.startsWith("-- Exercise 1, part 3.")'),true,'reset restores the SQL starter');
    await evaluate(`var field=document.querySelector('#r7-tx-rollback-stub-sql textarea');field.value='-- draft before reload';field.dispatchEvent(new Event('input'));`);
    await call('Page.reload');
    await ready('#r7-tx-rollback-stub-sql textarea');
    assert.equal(await evaluate('document.querySelector("#r7-tx-rollback-stub-sql textarea").value.includes("ROLLBACK;")'),true,'reload restores the comment-only starter');
    assert.equal(await evaluate('localStorage.getItem("cs301-week1-lang")'),'py','the SQL page leaves the stored language alone');
    for (const width of [1440,390]) {
      await call('Emulation.setDeviceMetricsOverride',{width,height:1100,deviceScaleFactor:1,mobile:width===390});
      for (const anchor of ['top','er-review','tx-review','cc-review','database','exercise-1','exercise-2','exercise-3','optional-practice','discussion','notebooks']) {
        await evaluate(`document.documentElement.style.scrollBehavior='auto';document.getElementById('${anchor}').scrollIntoView({behavior:'instant',block:'start'})`);
        assert.equal(await evaluate('document.documentElement.scrollWidth<=innerWidth'),true,`Recitation 7 ${anchor} @${width}`);
        const {data}=await call('Page.captureScreenshot',{format:'png',captureBeyondViewport:false});
        fs.writeFileSync(path.join(root,`.tmp/rec7-${anchor}-${width}.png`),Buffer.from(data,'base64'));
      }
      for (const target of ['#database .graph-figure.er-wide','#database details','#exercise-1 details[data-kind=answer]','#exercise-2 details[data-kind=answer]','#exercise-3 .graph-figure','#exercise-3 details[data-kind=answer]']) {
        await evaluate(`var el=document.querySelector('${target}');var d=el.closest('details');if(d)d.open=true;el.scrollIntoView({behavior:'instant',block:'start'});`);
        assert.equal(await evaluate('document.documentElement.scrollWidth<=innerWidth'),true,`Recitation 7 ${target} @${width}`);
        const {data}=await call('Page.captureScreenshot',{format:'png',captureBeyondViewport:false});
        fs.writeFileSync(path.join(root,`.tmp/rec7-detail-${target.replace(/[^a-z0-9]+/gi,'')}-${width}.png`),Buffer.from(data,'base64'));
      }
      await evaluate('document.querySelectorAll("details[open]").forEach(d=>d.open=false)');
    }
    await evaluate('localStorage.removeItem("cs301-week1-lang")');
    console.log('PASS Recitation 7 Home availability, four SQL editors, transaction keywords, figures, drafts/copy/reset/reload, stored language untouched, collapsed answers, desktop/mobile layout');

    await call('Emulation.setScriptExecutionDisabled', {value:true});
    await call('Page.navigate', {url:'file://' + path.join(root,'site/recitation1.html')});
    await ready('#p1-stub-java');
    assert.equal(await evaluate('document.querySelectorAll("textarea").length'),0);
    assert.equal(await evaluate('Array.from(document.querySelectorAll(".tab-panel")).filter(panel => getComputedStyle(panel).display !== "none").length'),72);
    assert.equal(await evaluate('document.querySelectorAll(".recitation-options a").length'),8);
    await evaluate('document.querySelector(".recitation-menu summary").focus()');
    await call('Input.dispatchKeyEvent',{type:'keyDown',key:'Enter',code:'Enter',text:'\r',windowsVirtualKeyCode:13});
    await call('Input.dispatchKeyEvent',{type:'keyUp',key:'Enter',code:'Enter',windowsVirtualKeyCode:13});
    assert.equal(await evaluate('document.querySelector(".recitation-menu").open'),true);
    console.log('PASS no-JavaScript fallback: all 72 original code panels readable');
    await call('Page.navigate', {url:'file://' + path.join(root,'site/recitation2.html')});
    await ready('#r2-p3-stub-java');
    assert.equal(await evaluate('document.querySelectorAll("textarea").length'),0);
    assert.equal(await evaluate('Array.from(document.querySelectorAll(".tab-panel")).filter(panel=>getComputedStyle(panel).display!=="none").length'),12);
    console.log('PASS Recitation 2 no-JavaScript fallback: all 12 code panels accessible');
    await call('Page.navigate', {url:'file://' + path.join(root,'site/recitation3.html')});
    await ready('#r3-lcs-stub-java');
    assert.equal(await evaluate('document.querySelectorAll("textarea").length'),0);
    assert.equal(await evaluate('Array.from(document.querySelectorAll(".tab-panel")).filter(panel=>getComputedStyle(panel).display!=="none").length'),24);
    console.log('PASS Recitation 3 no-JavaScript fallback: all 24 code panels accessible');
    await call('Page.navigate', {url:'file://' + path.join(root,'site/recitation4.html')});
    await ready('#r4-stops-stub-java');
    assert.equal(await evaluate('document.querySelectorAll("textarea").length'),0);
    assert.equal(await evaluate('Array.from(document.querySelectorAll(".tab-panel")).filter(panel=>getComputedStyle(panel).display!=="none").length'),24);
    console.log('PASS Recitation 4 no-JavaScript fallback: all 24 code panels accessible');
    await call('Page.navigate', {url:'file://' + path.join(root,'site/recitation5.html')});
    await ready('#r5-hashtable-stub-java');
    assert.equal(await evaluate('document.querySelectorAll("textarea").length'),0);
    assert.equal(await evaluate('Array.from(document.querySelectorAll(".tab-panel")).filter(panel=>getComputedStyle(panel).display!=="none").length'),12);
    console.log('PASS Recitation 5 no-JavaScript fallback: all 12 code panels accessible');
    await call('Page.navigate', {url:'file://' + path.join(root,'site/recitation6.html')});
    await ready('#r6-q1-stub-sql');
    assert.equal(await evaluate('document.querySelectorAll("textarea").length'),0);
    assert.equal(await evaluate('Array.from(document.querySelectorAll(".tab-panel")).filter(panel=>getComputedStyle(panel).display!=="none").length'),15);
    console.log('PASS Recitation 6 no-JavaScript fallback: all 15 SQL starters readable');
    await call('Page.navigate', {url:'file://' + path.join(root,'site/recitation7.html')});
    await ready('#r7-advisor-stub-sql');
    assert.equal(await evaluate('document.querySelectorAll("textarea").length'),0);
    assert.equal(await evaluate('Array.from(document.querySelectorAll(".tab-panel")).filter(panel=>getComputedStyle(panel).display!=="none").length'),4);
    console.log('PASS Recitation 7 no-JavaScript fallback: all 4 SQL starters readable');
    console.log('ALL CODE UI CHECKS PASSED');
  } finally {
    if (socket) socket.close();
    chrome.kill();
    await new Promise(resolve => chrome.exitCode !== null ? resolve() : chrome.once('exit',resolve));
    fs.rmSync(profile,{recursive:true,force:true});
  }
})().catch(error => {console.error(error);process.exitCode=1;});
