"""Headless Edge storyboard and uncapped 1080p frame timing. Run from any directory."""
import argparse
import json
import os
import subprocess
import threading
from datetime import datetime, timedelta, timezone
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
from urllib.parse import urlencode

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'shots'
SIZES = {'desktop': (1280, 720), 'mobile': (390, 844)}
ARGS = ['--mute-audio', '--use-angle=d3d11', '--enable-gpu', '--ignore-gpu-blocklist',
        '--disable-frame-rate-limit', '--disable-gpu-vsync']
ZERO = datetime(2026, 12, 31, 16, tzinfo=timezone.utc)
TIMES = [-50, -30, -20, -9.4, -6.4, -5, -2.4, -1.4, -.9, -.5, -.2,
         .15, .5, 1, 2, 2.5, 4, 4.6, 6.5, 15, 24, 36]
CASES = [('choose', '2026-12-22'), ('search', '2026-12-22'),
         ('waiting', '2026-12-22'), ('route', '2026-12-31T12:30:00Z'),
         ('tokyo', '2026-12-31T15:00:01Z')]
CASES += [(f'T{sec:+g}', (ZERO + timedelta(seconds=sec)).isoformat()) for sec in TIMES]
CASES += [('arrived', '2027-01-02T00:00:00Z')]


class Handler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        if self.path.split('?')[0] not in ('/', '/index.html'):
            return self.send_error(404)
        super().do_GET()

    def do_HEAD(self):
        self.send_response(200)
        self.end_headers()


def jobs(base, kinds, cover):
    if cover:
        params = dict(now=(ZERO + timedelta(seconds=8.36)).isoformat(), mute='', freeze='',
                      q='high', place='Asia/Shanghai')
        yield dict(name='cover', width=1200, height=630, url=base + urlencode(params),
                   path=str(ROOT / 'cover.png'))
        return
    for kind in kinds:
        width, height = SIZES[kind]
        for name, date in CASES:
            params = dict(now=date, mute='', freeze='', q='high')
            if name not in ('choose', 'search'):
                params['place'] = 'Asia/Shanghai'
            yield dict(name=name, url=base + urlencode(params), width=width, height=height,
                       path=str(OUT / f'{kind}-{name}.png'))
    if 'desktop' in kinds:
        yield dict(name='performance', width=1920, height=1080,
                   url=base + 'place=Asia/Shanghai&mute&now=2026-12-20T15:10:00Z')


def run_python(cases):
    from playwright.sync_api import sync_playwright
    errors = []

    def report(message):
        errors.append(str(message))
        print(message, flush=True)

    with sync_playwright() as p:
        browser = p.chromium.launch(channel='msedge', headless=True, args=ARGS)
        page = browser.new_page()
        page.on('pageerror', report)
        page.on('console', lambda m: report(m.text) if m.type == 'error' else None)
        for job in cases:
            page.set_viewport_size(dict(width=job['width'], height=job['height']))
            try:
                page.goto(job['url'])
            except Exception as exc:
                if 'ERR_NETWORK_ACCESS_DENIED' not in str(exc):
                    raise
                print('Loopback unavailable, loading local HTML')
                page.wait_for_timeout(250)
                for item in cases:
                    item['url'] = (ROOT / 'index.html').as_uri() + '?' + item['url'].split('?')[1]
                page.goto(job['url'])
            page.wait_for_function('window.__ready === true', timeout=15000)
            if job['name'] == 'search':
                page.locator('#query').fill('日本')
            if job['name'] == 'performance':
                page.wait_for_function('window.__stats.medianMs > 0', timeout=15000)
                print('1080p', page.evaluate('window.__stats'))
            else:
                page.screenshot(path=job['path'])
        browser.close()
    return int(bool(errors))


# The managed Windows sandbox can expose Playwright for Node only. The Python
# runner still serves the same HTML, supplies every case and builds both sheets.
NODE = r"""
const {chromium}=require('playwright');
const {cases,args}=JSON.parse(require('fs').readFileSync(0,'utf8'));
(async()=>{
 const b=await chromium.launch({channel:'msedge',headless:true,args});
 try{
  const p=await b.newPage();
  const error=m=>{console.error(m);process.exitCode=1};
  p.on('pageerror',error);
  p.on('console',m=>{if(m.type()==='error')error(m.text())});
  let local=false;
  for(const {width,height,name,url,path} of cases){
   const file=require('url').pathToFileURL(require('path').resolve('index.html')).href+'?'+url.split('?')[1];
   await p.setViewportSize({width,height});
   try{await p.goto(local?file:url)}catch(e){
    if(!String(e).includes('ERR_NETWORK_ACCESS_DENIED'))throw e;
    console.log('Loopback unavailable, loading local HTML');local=true;await p.waitForTimeout(250);await p.goto(file);
   }
   await p.waitForFunction(()=>window.__ready===true,null,{timeout:15000});
   if(name==='search')await p.locator('#query').fill('日本');
   if(name==='performance'){
    await p.waitForFunction(()=>window.__stats.medianMs>0,null,{timeout:15000});
    console.log('1080p',await p.evaluate(()=>window.__stats));
   }else await p.screenshot({path});
  }
 }finally{await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
"""


def sheet(kind):
    width, height, cols = (420, 236, 4) if kind == 'desktop' else (234, 506, 7)
    pitch = height + 28
    canvas = Image.new('RGB', (cols * width, ((len(CASES) + cols - 1) // cols) * pitch), '#172832')
    draw = ImageDraw.Draw(canvas)
    try:
        font = ImageFont.truetype('consola.ttf', 16)
    except OSError:
        font = ImageFont.load_default()
    for index, (name, _) in enumerate(CASES):
        x, y = index % cols * width, index // cols * pitch
        with Image.open(OUT / f'{kind}-{name}.png') as im:
            canvas.paste(im.resize((width, height), Image.Resampling.LANCZOS), (x, y + 28))
            if name == 'T-0.2' and im.convert('RGB').getbbox():
                print(f'{kind}: blackout is not black')
                return 1
        draw.text((x + 9, y + 4), name, font=font, fill='#ffdcaa')
    dest = OUT / f'sheet-{kind}.png'
    canvas.save(dest)
    print(dest)
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('target', choices=['cover'], nargs='?', help='generate only cover.png')
    parser.add_argument('--only', choices=SIZES, help='capture just one viewport and its sheet')
    options = parser.parse_args()
    cover = options.target == 'cover'
    if cover and options.only:
        parser.error('cover and --only cannot be combined')
    kinds = [options.only] if options.only else list(SIZES)
    if not cover:
        OUT.mkdir(exist_ok=True)
    with ThreadingHTTPServer(('127.0.0.1', 0), partial(Handler, directory=ROOT)) as server:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        cases = list(jobs(f'http://127.0.0.1:{server.server_port}/index.html?', kinds, cover))
        try:
            import playwright.sync_api  # noqa: F401
        except ModuleNotFoundError:
            print('Python Playwright unavailable, using installed Node Playwright', flush=True)
            env = os.environ.copy()
            modules = Path.home() / '.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules'
            if modules.is_dir():
                env.setdefault('NODE_PATH', str(modules))
            status = subprocess.run(['node', '-e', NODE], env=env, cwd=ROOT, input=json.dumps(
                dict(cases=cases, args=ARGS)), encoding='utf-8').returncode
        else:
            status = run_python(cases)
        server.shutdown()
    if status:
        return 1
    if cover:
        path = ROOT / 'cover.png'
        with Image.open(path) as im:
            if im.size != (1200, 630):
                raise ValueError(f'Unexpected cover size {im.size}')
            rgb = im.convert('RGB')
        rgb.save(path, optimize=True)
        size = path.stat().st_size
        print(path, size, 'bytes')
        return int(size >= 900_000)
    return int(any([sheet(kind) for kind in kinds]))


if __name__ == '__main__':
    raise SystemExit(main())
