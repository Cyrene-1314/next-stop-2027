"""Headless Edge storyboard and uncapped 1080p frame timing. Run from any directory."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
import json
import msvcrt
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
TIMES = [-78, *range(-72, -53, 2), *(round(-53 + i * .4, 1) for i in range(11)),
         *range(-48, -41, 2), -41, -34, -26, -20, -18, -12, -9.4, -7.4, -6.4, -5,
         -2.4, -1.4, -.9, -.65, -.5, -.2, .15, .3, .5, 1, 2, 2.5, 4, 4.6, 6.5, 7, 8, 9,
         11, 12, 15, 16, 20, 24, 25, 29, 31, 34, 36, 37, 38, 40, 42, 44]
CASES = [('choose', '2026-12-22'), ('search', '2026-12-22'),
         ('waiting', '2026-12-22'), ('inspection', '2026-12-30T09:55:00Z'),
         ('launch', '2026-12-30T10:00:10Z'), ('route', '2026-12-31T12:30:00Z'),
         ('lap', '2026-12-31T08:00:00Z'), ('lap2', '2026-12-31T08:00:02Z'),
         ('lap4', '2026-12-31T08:00:04Z'), ('before-stop', '2026-12-31T14:59:50Z'),
         ('at-stop', '2026-12-31T15:00:04Z'), ('after-stop', '2026-12-31T15:00:20Z'),
         ('running', '2026-12-31T23:00:00Z')]
CASES += [(f'T{sec:+g}', (ZERO + timedelta(seconds=sec)).isoformat()) for sec in TIMES]
CASES += [(f'last+{s}', (datetime(2027, 1, 1, 12, tzinfo=timezone.utc) + timedelta(seconds=s)).isoformat())
          for s in (20, 35, 70)]
CASES += [('arrived', '2027-01-03T00:00:00Z')]


def arrival_jobs(base):
    for kind, (width, height) in SIZES.items():
        for sec in range(-60, -9):
            stamp = ZERO + timedelta(seconds=sec)
            name = f'arrival-{kind}-{sec:+}'
            params = dict(now=stamp.isoformat(), mute='', freeze='', q='high', place='Asia/Shanghai')
            yield dict(name=name, group='arrival-' + kind, label=f'T{sec:+}', width=width, height=height,
                       url=base + urlencode(params), path=str(OUT / (name + '.png')))
    for sec in (0.3, 1.6, 4, 8, 12, 15, 20, 30, 34, 35, 37, 39, 41, 43, 44):
        stamp = ZERO + timedelta(seconds=sec)
        name = f'departure-{sec:g}'
        params = dict(now=stamp.isoformat(), mute='', freeze='', q='high', place='Asia/Shanghai')
        yield dict(name=name, group='departure', label=f'T+{sec:g}', width=1280, height=720,
                   url=base + urlencode(params), path=str(OUT / (name + '.png')))
    for index in range(21):
        sec = -40 + index / 5
        stamp = ZERO + timedelta(seconds=sec)
        name = f'flyby-{sec:+.1f}'
        params = dict(now=stamp.isoformat(), mute='', freeze='', q='high', place='Asia/Shanghai')
        yield dict(name=name, group='flyby', label=f'T{sec:+.1f}', width=1280, height=720,
                   url=base + urlencode(params), path=str(OUT / (name + '.png')))
    source = """
    const core=require('fs').readFileSync('index.html','utf8').split('/*CORE-BEGIN*/')[1].split('/*CORE-END*/')[0];
    console.log(Function(core+';return customs.size')());
    """
    size = int(subprocess.check_output(['node', '-e', source], cwd=ROOT))
    yield dict(name='custom-motion', group='custom-motion', width=1740, height=149*12,
               url=base+'mute&freeze&now=2026-12-22', path=str(OUT / 'custom-motion.png'))
    for first in range(0, size, 8):
        count = min(8, size - first)
        name = f'custom-{first}-{count}'
        yield dict(name=name, group='windows-custom', width=1740, height=count*149,
                   url=base+'mute&freeze&now=2026-12-22', path=str(OUT / (name + '.png')))


def custom_sheet(jobs):
    canvas = Image.new('RGB', (1740, sum(job['height'] for job in jobs)), '#0a1620')
    y = 0
    for job in jobs:
        with Image.open(job['path']) as im:
            canvas.paste(im, (0, y))
            y += im.height
    dest = OUT / 'windows-custom.png'
    canvas.save(dest)
    print(dest)
    return 0


GUIDE = """name => {
    if(name==='custom-motion')return customGuide(0,12,0,true);
    const [,first,count]=name.split('-');
    customGuide(+first,+count,.76);
}"""


def scenery_jobs(base):
    midnight = datetime(2027, 1, 1, tzinfo=timezone.utc)
    script = """
    const core=require('fs').readFileSync('index.html','utf8').split('/*CORE-BEGIN*/')[1].split('/*CORE-END*/')[0];
    console.log(JSON.stringify(Function(core+';return sceneryNames')()));
    """
    titles = json.loads(subprocess.check_output(['node', '-e', script], cwd=ROOT, encoding='utf8'))
    frames = []
    for z in range(14, -13, -1):
        stamp = midnight - timedelta(hours=z, minutes=2)
        frames.append(('scenery', f'UTC{z:+}', stamp, 'London'))
        if z in (14, 12, 9, 8, 3, 0, -4, -9, -11):
            frames.append(('scenery-mobile', f'UTC{z:+}', stamp, 'London'))
    # Anchorage to the Marquesas and the return from Shanghai's own show.
    for i in range(10):
        frames.append(('sweep', f'pass-{i}', midnight + timedelta(hours=9, seconds=20+i), 'Shanghai'))
    for i in range(10):
        frames.append(('sweep', f'local-{i}', ZERO + timedelta(seconds=34+i), 'Shanghai'))
    for label in ('far', 'mid', 'near'):
        frames.append(('detail', label, ZERO + timedelta(hours=5, minutes=37, seconds=1), 'Shanghai'))
    for group, label, stamp, place in frames:
        kind = 'mobile' if group.endswith('mobile') else 'desktop'
        width, height = SIZES[kind]
        name = group + '-' + label
        if label.startswith('UTC'):
            label += '   ' + titles[14 - int(label[3:])]
        params = dict(now=stamp.isoformat(), mute='', freeze='', q='high', place=place)
        yield dict(name=name, group=group, label=label, width=width, height=height,
                   url=base + urlencode(params), path=str(OUT / (name + '.png')))


DETAIL = """name => {
    moveView(1);
    const requested={far:1,mid:2.1,near:MAX_DETAIL}[name.split('-')[1]];
    focusAt(requested);
    if (detail!==requested || zoom!==1) throw Error('Unexpected globe focus');
}"""


def globe_jobs(base, kinds):
    start = datetime(2026, 12, 30, 10, tzinfo=timezone.utc)
    end = datetime(2027, 1, 1, 12, tzinfo=timezone.utc)
    parked = datetime(2026, 12, 22, tzinfo=timezone.utc)
    lap = start + timedelta(hours=12)
    running = ZERO + timedelta(hours=5, minutes=17)
    frames = [('parked', parked), ('pick', parked), ('mini', running)]
    frames += [(f'zoom-{n / 10:.1f}', running) for n in [*range(0, 22, 3), 22]]
    frames += [(f'launch{s:+}', start + timedelta(seconds=s)) for s in (-3, 1, 3, 5, 7, 9)]
    frames += [('lap', lap), ('running', running)]
    frames += [(f'E{s:+}', end + timedelta(seconds=s)) for s in (-10, 2, 6, 9, 13, 18, 25, 35, 50, 70)]
    frames += [('jan3', datetime(2027, 1, 3, tzinfo=timezone.utc))]
    for kind in kinds:
        width, height = SIZES[kind]
        for label, stamp in frames:
            params = dict(now=stamp.isoformat(), mute='', freeze='', q='high')
            if label != 'pick':
                params['place'] = 'Asia/Shanghai'
            name = f'globe-{kind}-{label}'
            yield dict(name=name, label=label, width=width, height=height,
                       url=base + urlencode(params), path=str(OUT / (name + '.png')))


# Seek the same camera flight as a click, keeping the simulation clock frozen.
SEEK = """elapsed => {
    const at=clockView()-elapsed;
    flight={at, from:0, to:1};choice=1;render();
    if (elapsed>0 && !zoom) throw Error('Camera failed to move');
}"""


CHECK_SKY = """() => {
    const boxes=wordHits.slice(0,lettering.length);
    if(boxes.length!==lettering.length || !burstWords.every(Boolean))
        throw Error('Missing greeting or firework destination');
    for(const [i,a] of boxes.entries()){
        if(a.x-a.w/2<0||a.x+a.w/2>W||a.y-a.h/2<0||a.y+a.h/2>H)
            throw Error('Out of bounds: '+a.item.text);
        for(const b of boxes.slice(0,i))
            if(Math.abs(a.x-b.x)<(a.w+b.w)/2&&Math.abs(a.y-b.y)<(a.h+b.h)/2)
                throw Error('Overlapping greetings: '+a.item.text+' / '+b.item.text);
    }
    const cv=document.createElement('canvas');cv.width=90;cv.height=94;
    const g=cv.getContext('2d',{willReadFrequently:true});
    g.font=lettering[0].tile.getContext('2d').font;
    const signature=ch=>{g.clearRect(0,0,90,94);g.fillText(ch,10,64);return cv.toDataURL()};
    const missing=new Set([0x378,0xffff,0x10ffff].map(n=>signature(String.fromCodePoint(n))));
    for(const ch of new Set(lettering.map(w=>w.item.text).join('')))
        if(!/[\\p{M}\\p{Z}]/u.test(ch)&&missing.has(signature(ch)))throw Error('Missing glyph '+ch);
}"""


def station_jobs(base):
    # Evaluate the production time-zone table, including non-hour offsets and DST.
    script = """
    const core=require('fs').readFileSync('index.html','utf8').split('/*CORE-BEGIN*/')[1].split('/*CORE-END*/')[0];
    const {route,findPlace,newYearInstant,tradition}=Function(core+';return {route,findPlace,newYearInstant,tradition}')();
    const kits=['Tokyo','Madrid','Athens','Nairobi','Rio de Janeiro','Honolulu','Reykjavík','Moscow','Berlin',
      'London','Bangkok','Manila','New Delhi','Dubai','Santiago','New York','Sydney','Toronto','Vienna','Shanghai','Baker Island'];
    const cities=[...kits.map(findPlace),...route(2027,null)];
    console.log(JSON.stringify(cities.map(c=>[c.en,tradition(c).kit,newYearInstant(c.tz,2027)])));
    """
    rows = json.loads(subprocess.check_output(['node', '-e', script], cwd=ROOT, encoding='utf8'))
    assert len(set(row[1] for row in rows[:21])) == 21 and len(rows) == 59
    for tag, sec in [('a', -20), ('b', 8)]:
        for index, (place, kit, instant) in enumerate(rows):
            stamp = datetime.fromtimestamp(instant / 1000 + sec, timezone.utc).isoformat()
            name = f'station-{tag}-{index:02}'
            yield dict(name=name, label=f'{index + 1:02}   {kit}   {place}', width=960, height=540,
                       url=base + urlencode(dict(now=stamp, mute='', freeze='', q='high', place=place)),
                       path=str(OUT / (name + '.png')))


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


def jobs(base, kinds, cover, people):
    if people:
        for name, width, height in [('people', 1500, 1824), ('people-small', 820, 410)]:
            yield dict(name=name, width=width, height=height, url=base + 'mute&freeze&now=2026-12-22',
                       path=str(OUT / f'{name}.png'))
        return
    if cover:
        params = dict(now=(ZERO + timedelta(seconds=24.5)).isoformat(), mute='', freeze='',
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
    for kind in kinds:
        width, height, dpr = (1920, 1080, 1) if kind == 'desktop' else (390, 844, 2)
        for name, date in [('wait', '2026-12-31T08:00:00Z'), ('platform', '2026-12-31T15:59:42Z'), ('reel', '2026-12-31T15:59:30Z'), ('windows', '2026-12-31T16:00:15Z'), ('globe', '2026-12-22'),
                           ('galaxy', '2027-01-01T12:00:14Z'), ('sweep', '2027-01-01T09:00:24Z'),
                           ('return', '2026-12-31T16:00:38Z')]:
            yield dict(name=f'perf-{kind}-{name}', width=width, height=height, dpr=dpr,
                       url=base + 'place=Asia/Shanghai&mute&q=high&now=' + date)


@contextmanager
def edge_profile():
    """Lend a reusable Edge profile, one per concurrent browser.

    Never launch Edge with a throwaway profile: each new profile makes Edge probe the Windows
    account with a blank password, and ten probes in ten minutes lock that account.
    """
    home = OUT / '.edge' / os.environ.get('USERNAME', 'user')
    home.mkdir(parents=True, exist_ok=True)
    for slot in range(16):
        with open(home / f'{slot}.lock', 'w') as handle:
            try:
                msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
            except OSError:
                continue
            yield str(home / f'profile-{slot}')
            return
    raise RuntimeError('No free Edge profile')


def run_python(cases):
    with edge_profile() as profile:
        return run_browser(cases, profile)


def run_browser(cases, profile):
    from playwright.sync_api import sync_playwright, TimeoutError as playwright_timeout
    errors = []

    def report(message):
        errors.append(str(message))
        print(message, flush=True)

    with sync_playwright() as p:
        browser = p.chromium.launch_persistent_context(
            profile, channel='msedge', headless=True, args=ARGS, device_scale_factor=cases[0].get('dpr', 1))
        def new_page():
            page = browser.new_page()
            page.bring_to_front()
            page.on('pageerror', report)
            page.on('console', lambda m: report(m.text) if m.type == 'error' else None)
            return page

        page = new_page()
        for job in cases:
            page.set_viewport_size(dict(width=job['width'], height=job['height']))
            try:
                page.goto(job['url'])
            except Exception as exc:
                if 'ERR_NETWORK_ACCESS_DENIED' not in str(exc):
                    raise
                print('Loopback unavailable, loading local HTML')
                # The denied tab can still navigate to Edge's error page.
                page.close()
                page = new_page()
                page.set_viewport_size(dict(width=job['width'], height=job['height']))
                for item in cases:
                    item['url'] = (ROOT / 'index.html').as_uri() + '?' + item['url'].split('?')[1]
                page.goto(job['url'])
            page.wait_for_function('window.__ready === true', timeout=15000)
            if job['name'].startswith('custom-'):
                page.evaluate(GUIDE, job['name'])
            if job['name'].startswith('detail-'):
                page.evaluate(DETAIL, job['name'])
            if job['name'].endswith('-E+50'):
                page.evaluate(CHECK_SKY)
            if '-zoom-' in job['name']:
                page.evaluate(SEEK, round(float(job['name'].split('-zoom-')[1]) * 1000))
            if job['name'].startswith('people'):
                page.evaluate('(small) => peopleGuide(small)', job['name'] == 'people-small')
            if job['name'] == 'search':
                page.locator('#query').fill('日本')
            if job['name'].startswith('perf-'):
                page.wait_for_function('window.__stats.medianMs > 0', timeout=15000)
                print(job['name'], page.evaluate('window.__stats'))
            else:
                if job['name'].endswith('-mini'):
                    page.locator('#mini').screenshot(path=job['path'])
                else:
                    try:
                        page.screenshot(path=job['path'], timeout=8000)
                    except playwright_timeout as exc:
                        if '1909' in str(exc):
                            raise
                        print('Reactivating timed-out tab:', job['name'])
                        page.bring_to_front()
                        page.screenshot(path=job['path'], timeout=10000)
        browser.close()
    return int(bool(errors))


# The managed Windows sandbox can expose Playwright for Node only. The Python
# runner still serves the same HTML, supplies every case and builds both sheets.
NODE = r"""
const {chromium}=require('playwright');
const {cases,args,profile,seek,checkSky,detail,guide}=JSON.parse(require('fs').readFileSync(0,'utf8'));
(async()=>{
 const b=await chromium.launchPersistentContext(profile,{channel:'msedge',headless:true,args,deviceScaleFactor:cases[0].dpr||1});
 try{
  const error=m=>{console.error(m);process.exitCode=1};
  async function newPage(){
    const page=await b.newPage();
    await page.bringToFront();
    page.on('pageerror',error);
    page.on('console',m=>{if(m.type()==='error')error(m.text())});
    return page;
  }
  let p=await newPage();
  let local=false;
  for(const {width,height,name,url,path} of cases){
   const file=require('url').pathToFileURL(require('path').resolve('index.html')).href+'?'+url.split('?')[1];
   await p.setViewportSize({width,height});
   try{await p.goto(local?file:url)}catch(e){
    if(!String(e).includes('ERR_NETWORK_ACCESS_DENIED'))throw e;
    console.log('Loopback unavailable, loading local HTML');local=true;
    await p.close();p=await newPage();await p.setViewportSize({width,height});await p.goto(file);
   }
   await p.waitForFunction(()=>window.__ready===true,null,{timeout:15000});
   if(name.startsWith('custom-'))await p.evaluate('('+guide+')('+JSON.stringify(name)+')');
   if(name.startsWith('detail-'))await p.evaluate('('+detail+')('+JSON.stringify(name)+')');
   if(name.endsWith('-E+50'))await p.evaluate('('+checkSky+')()');
   if(name.includes('-zoom-'))await p.evaluate('('+seek+')('+Math.round(Number(name.split('-zoom-')[1])*1000)+')');
   if(name.startsWith('people'))await p.evaluate(small=>peopleGuide(small),name==='people-small');
   if(name==='search')await p.locator('#query').fill('日本');
   if(name.startsWith('perf-')){
    await p.waitForFunction(()=>window.__stats.medianMs>0,null,{timeout:15000});
    console.log(name,await p.evaluate(()=>window.__stats));
   }else if(name.endsWith('-mini'))await p.locator('#mini').screenshot({path});
   else try{await p.screenshot({path,timeout:8000})}
   catch(e){
    if(e.name!=='TimeoutError'||String(e).includes('1909'))throw e;
    console.log('Reactivating timed-out tab:',name);
    await p.bringToFront();await p.screenshot({path,timeout:10000});
   }
  }
 }finally{await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
"""


def sheet(kind, cases=None):
    width, height, cols = (420, 236, 4) if kind == 'desktop' else (234, 506, 7)
    if cases:
        width, height, cols = (216, 468, 6) if kind == 'globe-mobile' else (448, 252, 5)
        width, height, cols = {
            'scenery': (576, 324, 3), 'scenery-mobile': (312, 675, 3),
            'sweep': (440, 248, 5), 'detail': (640, 360, 1), 'departure': (448, 252, 5), 'arrival-desktop': (408, 230, 6),
            'arrival-mobile': (216, 468, 6), 'flyby': (448, 252, 5)
        }.get(kind, (width, height, cols))
        entries = [(job['label'], job['path']) for job in cases]
    else:
        entries = [(name, OUT / f'{kind}-{name}.png') for name, _ in CASES]
    pitch = height + 28
    canvas = Image.new('RGB', (cols * width, ((len(entries) + cols - 1) // cols) * pitch), '#172832')
    draw = ImageDraw.Draw(canvas)
    try:
        font = ImageFont.truetype('msyh.ttc' if kind.startswith('scenery') else 'consola.ttf', 16)
    except OSError:
        font = ImageFont.load_default()
    for index, (name, path) in enumerate(entries):
        x, y = index % cols * width, index // cols * pitch
        with Image.open(path) as im:
            if name == 'mini':
                side = min(width, height)
                canvas.paste(im.resize((side, side), Image.Resampling.LANCZOS),
                             (x + (width - side) // 2, y + 28 + (height - side) // 2))
            else:
                canvas.paste(im.resize((width, height), Image.Resampling.LANCZOS), (x, y + 28))
            if name == 'T-0.2' and im.convert('RGB').getbbox():
                print(f'{kind}: blackout is not black')
                return 1
        draw.text((x + 9, y + 4), name, font=font, fill='#ffdcaa')
    dest = OUT / (f'{kind}.png' if cases else f'sheet-{kind}.png')
    canvas.save(dest)
    print(dest)
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('target', choices=['cover', 'people', 'stations', 'globe', 'scenery', 'arrival'], nargs='?', help='generate the arrival, window, station, globe and scenery sheets or cover')
    parser.add_argument('--only', choices=SIZES, help='capture just one viewport and its sheet')
    options = parser.parse_args()
    cover = options.target == 'cover'
    people = options.target == 'people'
    if options.target not in (None, 'globe') and options.only:
        parser.error('use --only with storyboard shots')
    kinds = [options.only] if options.only else list(SIZES)
    if not cover:
        OUT.mkdir(exist_ok=True)
    with ThreadingHTTPServer(('127.0.0.1', 0), partial(Handler, directory=ROOT)) as server:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        base = f'http://127.0.0.1:{server.server_port}/index.html?'
        stations = options.target == 'stations'
        globe = options.target == 'globe'
        scenery = options.target == 'scenery'
        arrival = options.target == 'arrival'
        cases = list(arrival_jobs(base) if arrival else scenery_jobs(base) if scenery else globe_jobs(base, kinds) if globe else
                     station_jobs(base) if stations else jobs(base, kinds, cover, people))
        try:
            import playwright.sync_api  # noqa: F401
            capture = run_python
        except ModuleNotFoundError:
            print('Python Playwright unavailable, using installed Node Playwright', flush=True)
            env = os.environ.copy()
            modules = Path.home() / '.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules'
            if modules.is_dir():
                env.setdefault('NODE_PATH', str(modules))

            def capture(batch):
                with edge_profile() as profile:
                    return subprocess.run(['node', '-e', NODE], env=env, cwd=ROOT, input=json.dumps(
                        dict(cases=batch, args=ARGS, profile=profile, seek=SEEK, checkSky=CHECK_SKY,
                             detail=DETAIL, guide=GUIDE)), encoding='utf-8').returncode

        if stations or globe or scenery or arrival:
            with ThreadPoolExecutor(max_workers=4) as pool:
                status = sum(pool.map(capture, [cases[i::4] for i in range(4)]))
        elif options.target:
            status = capture(cases)
        else:
            batches = [[job for job in cases if Path(job.get('path', '')).name.startswith(k + '-')]
                       for k in kinds]
            batches = [batch[i::2] for batch in batches for i in range(2)]
            with ThreadPoolExecutor(max_workers=len(batches)) as pool:
                status = sum(pool.map(capture, batches))
            # Time each viewport alone, with its requested DPR.
            for kind in kinds:
                status |= capture([job for job in cases if job['name'].startswith('perf-' + kind)])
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
    if people:
        return 0
    if arrival:
        groups = ('arrival-desktop', 'arrival-mobile', 'flyby', 'departure', 'windows-custom')
        with ThreadPoolExecutor(max_workers=4) as pool:
            tasks = []
            for group in groups:
                batch = [job for job in cases if job['group'] == group]
                tasks.append(pool.submit(custom_sheet, batch) if group == 'windows-custom'
                             else pool.submit(sheet, group, batch))
            return int(any(task.result() for task in tasks))
    if scenery:
        return int(any([sheet(group, [job for job in cases if job['group'] == group])
                        for group in ('scenery', 'scenery-mobile', 'sweep', 'detail')]))
    if globe:
        return int(any([sheet('globe-' + k, [job for job in cases if job['name'].startswith('globe-' + k)])
                        for k in kinds]))
    if stations:
        return int(any([sheet('stations-' + tag, [job for job in cases if job['name'].startswith('station-' + tag)])
                        for tag in ('a', 'b')]))
    return int(any([sheet(kind) for kind in kinds]))


if __name__ == '__main__':
    raise SystemExit(main())
