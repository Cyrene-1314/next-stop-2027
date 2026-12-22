import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
const html=readFileSync(new URL('../index.html',import.meta.url),'utf8');
const core=html.split('/*CORE-BEGIN*/')[1].split('/*CORE-END*/')[0];
const {cities,route,journey,stateAt,newYearInstant,offsetAt,countdown,minutes,findPlace,search,calibrate,countdownCue,BLACKOUT,phase,trainPose,railPose,filmFor,localReels,filmBeats,reel,rehearsalLead,priorityLead,syncLead,sceneryNames,terrainZone,cellProgress,sceneryAt,sweep,coverage,longitude,stationLongitude,wrapDegrees,launchAt,firstAt,endAt,launchDate,tradition,passengerList,greeting,stories,closeTravel,stationMode,previewBlocked,clockLocked,motionEvents,S,speedAt}=
  Function(core+'\nreturn {cities,route,journey,stateAt,newYearInstant,offsetAt,countdown,minutes,findPlace,search,calibrate,countdownCue,BLACKOUT,phase,trainPose,railPose,filmFor,localReels,filmBeats,reel,rehearsalLead,priorityLead,syncLead,sceneryNames,terrainZone,cellProgress,sceneryAt,sweep,coverage,longitude,stationLongitude,wrapDegrees,launchAt,firstAt,endAt,launchDate,tradition,passengerList,greeting,stories,closeTravel,stationMode,previewBlocked,clockLocked,motionEvents,S,speedAt}')();
const sh=findPlace('Asia/Shanghai'), midnight=Date.parse('2026-12-31T16:00:00Z');
assert.equal(sh.cn,'上海');
assert.equal(newYearInstant(sh.tz,2027),midnight);
for(const [city,h] of Object.entries({'上海':8,'加德满都':5.75,'阿德莱德':10.5,'查塔姆':13.75,'马克萨斯':-9.5,'圣约翰斯':-3.5,'悉尼':11,'奥克兰':13,'圣地亚哥':-3,'尤克拉':8.75,'达尔文':9.5})){
  assert.equal(offsetAt(newYearInstant(findPlace(city).tz,2027),2027),h,city);
}
for(const [delta,arrived,year] of [[-1,false,2027],[0,true,2027],[604799999,true,2027],[604800000,false,2028]]){
  const state=stateAt(sh.tz,midnight+delta);
  assert.equal(state.arrived,arrived);assert.equal(state.year,year);
}
assert.equal(stateAt(sh.tz,Date.parse('2027-12-30')).instant,Date.parse('2027-12-31T16:00:00Z'));
for(const year of [2027,2028]){
  const stops=route(year,sh);
  assert.equal(stops[0].offset,14);assert.equal(stops.at(-1).offset,-12);
  for(const [i,s] of stops.entries()){
    if(i)assert.ok(stops[i-1].instant<s.instant);
    const j=journey(stops,s.instant-1);
    assert.equal(j.next,s);assert.equal(j.prev,stops[i-1]);
    assert.equal(journey(stops,s.instant).next,stops[i+1]);
  }
  for(const tz of [...cities.map(c=>c.tz),...Intl.supportedValuesOf('timeZone')]){
    const t=newYearInstant(tz,year);
    assert.ok(stops.some(s=>s.instant===t),tz);
  }
  console.log(year,cities.length,'cities,',stops.length,'stops OK');
}
const beijing=route(2027,findPlace('Beijing'));
assert.equal(journey(beijing,midnight-1).next.cn,'北京');
assert.equal(journey(beijing,midnight-1).left,1);
assert.equal(journey(beijing,midnight).prev.cn,'北京');
assert.equal(journey(beijing,Date.parse('2026-12-31T12:30Z')).next.cn,'悉尼');
assert.equal(countdown(810873000),'9 天 09:14:33');
assert.equal(countdown(1),'00:00:01');assert.equal(countdown(-100),'00:00:00');
assert.equal(minutes(3599999),'60:00');assert.equal(minutes(60001),'01:01');
for(const [q,city] of [['中国','拉萨'],['日本','大阪'],['日本','东京'],['bj','北京'],['beijing','北京'],['Hong Kong','香港'],['Winnipeg','Winnipeg']])
  assert.ok(search(q).some(c=>c.cn===city),q);
assert.equal(calibrate([]),0);
assert.equal(calibrate([{utc:1000,mid:1200,rtt:20}]),0);
assert.equal(calibrate([{utc:2000,mid:500,rtt:20}]),2000);
assert.equal(calibrate([{utc:2000,mid:955,rtt:10},{utc:3000,mid:1045,rtt:10}]),2000);
for(let n=10;n>0;n--){
  assert.equal(countdownCue(-n-.001).digit,n===10?0:n+1);
  assert.equal(countdownCue(-n).digit,n);
  assert.equal(countdownCue(-n).morph,0);
  assert.equal(countdownCue(-n+.36).morph,1);
}
assert.equal(countdownCue(-.85).morph,1);
assert.equal(countdownCue(-.8).gather,0);
assert.equal(countdownCue(-.65).gather,1);
assert.equal(countdownCue(-.5).gather,1);
assert.equal(BLACKOUT,-.32);
for(const t of [-.321,-.32,-.001,0])assert.equal(countdownCue(t).black,t>=-.32&&t<0);
assert.equal(search('zzzzzzz').length,0);
for(const year of [2027,2028,2032]){
  const depart=Date.UTC(year-1,11,30,10),first=Date.UTC(year-1,11,31,10),last=Date.UTC(year,0,1,12);
  const stops=route(year,sh),events=motionEvents(year,stops);
  for(const [ms,name] of [[depart-1,'parked'],[depart,'lap'],[first-1,'lap'],[first,'running'],[last-1,'running'],[last,'done']])
    assert.equal(phase(ms,year),name);
  assert.equal(launchAt(year),depart);
  assert.equal(firstAt(year),first);
  assert.equal(endAt(year),last);
  assert.equal(first-depart,24*3600000);
  assert.equal(last-first,26*3600000);
  assert.equal(longitude(depart-5000,year),-150);
  assert.equal(longitude(depart,year)-longitude(first,year),360);
  assert.equal(longitude(last,year),-900);
  assert.equal(longitude(last+1000,year),-900);
  for(let ms=depart;ms<last;ms+=60000)
    assert.equal(longitude(ms,year)-longitude(ms+60000,year),.25);
  for(const s of stops)assert.equal(wrapDegrees(longitude(s.instant,year)),stationLongitude(s.offset));
  for(const [offset,deg] of [[14,-150],[12,180],[8,120],[0,0],[-12,180]])assert.equal(stationLongitude(offset),deg);
  for(const [city,date] of [['Shanghai','12月30日 18:00'],['Los Angeles','12月30日 02:00'],['Kiritimati','12月31日 00:00']])
    assert.equal(launchDate(findPlace(city).tz,year),date);
  assert.equal(phase(Date.UTC(year,0,8),year+1),'parked');
  assert.equal(speedAt(depart-1,events),0);
  assert.equal(S(depart-40000000,events),S(depart,events));
  assert.equal(speedAt(depart,events),0);
  assert.equal(speedAt(depart+12000,events),90);
  for(const s of stops){
    assert.equal(speedAt(s.instant,events),0);
    const restart=s.mine?13000:14000;
    assert.equal(speedAt(s.instant+restart,events),0);
    assert.equal(speedAt(s.instant+restart+12000,events),s.instant===last?0:90);
    assert.equal(S(s.instant,events),S(s.instant+restart,events));
  }
  assert.equal(S(last+86400000,events),S(last,events));
  assert.equal(stops[1].instant-stops[0].instant,900000);
  assert.equal(speedAt(first+450000,events),90);
  for(const [at,b,h,r] of events){
    for(const offset of [-b,0,h,h+r]){
      const t=at+offset*1000;
      const d=S(t+1,events)-S(t-1,events);
      assert.ok(d>=-.0001&&d<=.181,'motion discontinuity '+d);
    }
  }
  let previous=0;
  for(let t=first-26000;t<=last+30000;t+=1000){
    const d=S(t,events);
    assert.ok(d>=previous-.0001);previous=d;
  }
  for(const t of [depart-1,depart,first-1])assert.deepEqual(passengerList(stops,t),[]);
  for(const [i,s] of stops.entries()){
    const after=passengerList(stops,s.instant),before=passengerList(stops,s.instant-1);
    assert.deepEqual(after.slice(0,before.length),before);
    assert.equal(after.length-before.length,s.cn==='贝克岛'?0:3);
    assert.equal(new Set(after.map(r=>r.seat)).size,after.length);
    for(const r of after){
      assert.ok(r.station<=i);
      assert.equal(r.origin,stops[r.station].tz);
      assert.ok(tradition(stops[r.station]).roles.includes(r.id));
    }
  }
  for(const t of [depart,stops.find(s=>s.mine).instant,last]){
    for(const d of [-90000,0,90000])assert.ok(clockLocked(t+d,stops.find(s=>s.mine).instant,year));
    assert.ok(!clockLocked(t-90001,stops.find(s=>s.mine).instant,year));
  }
  const own=stops.find(s=>s.mine).instant;
  assert.equal(previewBlocked(own-75001,own,year),false);
  assert.equal(previewBlocked(own-75000,own,year),true);
  assert.equal(previewBlocked(own+38000,own,year),false);
  assert.equal(previewBlocked(last-30001,own,year),false);
  assert.equal(previewBlocked(last-30000,own,year),true);
  assert.equal(previewBlocked(depart-15001,own,year),false);
  assert.equal(previewBlocked(depart-15000,own,year),true);
  assert.equal(previewBlocked(depart+8999,own,year),true);
  assert.equal(previewBlocked(depart+9000,own,year),false);
  assert.equal(previewBlocked(last+59999,own,year),true);
  assert.equal(previewBlocked(last+60000,own,year),false);
  assert.equal(previewBlocked(last+60000,last,year),true);
  assert.equal(previewBlocked(last+94000,last,year),false);
}
const seen=new Set();
for(const c of cities){
  const v=tradition(c);
  assert.notEqual(v.region,'*',c.en);
  seen.add(v.kit);
  assert.ok(v.line&&v.lang&&(v.kit==='U'||v.wish));
  if(v.kit!=='U')assert.equal(v.roles.length,5);
}
assert.equal(seen.size,21);
assert.equal(tradition(findPlace('Montreal')).wish,'Bonne année');
assert.equal(tradition(findPlace('Dubai')).lang,'ar');
assert.equal(tradition(findPlace('Los Angeles')).kit,'Q');
assert.equal(tradition(findPlace('America/Winnipeg')).kit,'R');
assert.equal(tradition(findPlace('Europe/Budapest')).kit,'H');
assert.equal(tradition(findPlace('Europe/Budapest')).line,'');
assert.equal(tradition(findPlace('Asia/Jayapura')).lang,'id');
for(const tz of Intl.supportedValuesOf('timeZone')){
  const local=tradition(findPlace(tz));
  assert.ok(/^[A-U]$/.test(local.kit),tz);
  assert.ok(local.lang&&local.wish,tz);
}
assert.equal(tradition(findPlace('Asia/Shanghai')).wish,'新年快乐');
assert.equal(tradition(findPlace('Tokyo')).wish,'あけましておめでとう');
for(const [dt,mine,mode] of [[-60,true,'film'],[-60.1,true,'line'],[-26,false,'stop'],[0,true,'film'],
  [0,false,'stop'],[25.9,false,'stop'],[26,false,'line'],[38,true,'line']])assert.equal(stationMode(dt,mine),mode);
assert.equal(greeting(11.999),null);
assert.equal(greeting(12).lang,'en');
assert.equal(greeting(13.5).lang,'ja');
assert.equal(greeting(16.5).lang,'ar');
assert.equal(greeting(29.99).lang,'id');
assert.equal(greeting(30),null);
assert.equal(new Set(stories.flat()).size,18);
for(const span of [4.45,4.8,1.68]){
  for(const sparse of [true,false]){
    let last=0;
    for(let i=1300;i<=3400;i++){
      const x=closeTravel(i/100,span,sparse);
      assert.ok(x>=last);last=x;
    }
    assert.ok(last>=12.65+span*.68);
  }
}
assert.equal(sceneryNames.length,27);
assert.equal(new Set(sceneryNames).size,27);
for(const [tz,expected] of [[13.75,14],[10.5,11],[4.5,5],[-3.5,-4],[-9.5,-10],[-3.25,-3]])
  assert.equal(terrainZone(tz),expected);
for(const year of [2027,2028,2032]){
  const stops=route(year,sh),depart=launchAt(year),first=firstAt(year);
  const sample=ms=>sceneryAt(ms,year,stops);
  const visited=new Set(),lap=new Set();
  for(const s of stops){
    const z=terrainZone(s.offset);
    assert.ok(sceneryNames[14-z]);
    assert.equal(sample(s.instant-1).to,z);
    assert.equal(sample(s.instant).from,z);
    visited.add(z);
    if(s!==stops.at(-1)){
      const start=s.instant+(s.mine?34000:20000);
      const end=start+(s.mine?10000:9000);
      assert.equal(sample(start).u,0);
      assert.equal(sample(end).u,1);
      for(const edge of [start,end])assert.ok(Math.abs(sample(edge+1).u-sample(edge-1).u)<.0002);
    }
  }
  assert.equal(visited.size,27);
  for(let t=depart;t<first;t+=60000){
    const z=sample(t).to;
    assert.equal(z,cellProgress(t,year).offset);
    assert.ok(sceneryNames[14-z]);
    lap.add(z);
  }
  assert.equal(lap.size,24);
  assert.equal(sample(first-1).to,sample(first).from);
  for(let h=0;h<50;h++){
    for(const n of [4,12]){
      for(let j=1;j<=n;j++){
        const t=depart+3600000*(h+j/n),at=cellProgress(t,year,n);
        assert.equal(cellProgress(t-1,year,n).dots,j-1);
        assert.equal(at.dots,j%n===0&&h<49?0:j);
        assert.equal(at.steps,h*n+j);
      }
    }
  }
  assert.equal(cellProgress(endAt(year),year).offset,-12);
  assert.equal(cellProgress(first+6.5*3600000,year).minutes,30);
}
for(let layer=0;layer<4;layer++){
  let last=-Infinity;
  for(let k=0;k<=1000;k++){
    const pos=sweep(k/1000,layer);
    assert.ok(pos>=last&&(!k||pos-last<.003));last=pos;
    assert.equal(coverage(0,layer,k/1000),0);
    assert.equal(coverage(1,layer,k/1000),1);
  }
  assert.ok(coverage(.5,layer,.1)>coverage(.5,layer,.9));
}
assert.ok(sweep(.5,0)<sweep(.5,3));
console.log('27 landscapes, 24 lap cells, layered sweeps and 5-minute lights OK');
assert.deepEqual([rehearsalLead,priorityLead,syncLead],[62,75,90]);
assert.equal(filmFor(findPlace('Baker Island')).join(' '),'wave birds stars shell moon feather');
const designers=new Set(Array.from(html.matchAll(/objects\(\w+,'([^']+)'/g),m=>m[1].split(' ')).flat());
for(const [place,objects] of localReels){
  assert.equal(objects.length,5,place);
  for(const id of objects)assert.ok(designers.has(id),place+' missing '+id);
}
for(const c of [...cities,...Intl.supportedValuesOf('timeZone').map(findPlace)]){
  const shots=filmFor(c);
  assert.equal(shots.length,6,c.cn);
  assert.equal(new Set(shots).size,6,c.cn);
}
for(let j=0;j<5;j++)assert.ok(Math.abs(reel(filmBeats[j])-j)<.00001);
assert.ok(Math.abs(reel(-21)-5)<1e-8);
for(let i=-3800;i<=-2100;i++)assert.ok(reel(i/100)>=reel((i-1)/100)-1e-8);
for(const [w,h] of [[1280,720],[1920,1080],[390,844],[360,640],[844,390]]){
  for(const reduced of [true,false])for(let tick=-620;tick<=440;tick++){
    const t=tick/10,r=railPose(t,w,h,reduced),g=trainPose(t,w,h,reduced);
    const hint=w+'x'+h+' t='+t;
    if(r.turn>0&&r.turn<1)assert.equal(g.kind,'none',hint);
    if(g.kind==='none')continue;
    const front=g.kind==='front';
    assert.equal(r.turn,front?1:0,hint);
    const [a,b]=g.wheels;
    const left=front?r.point(g.z-1,-1):[a[0],r.y];
    const right=front?r.point(g.z-1,1):[b[0],r.y];
    assert.ok(Math.hypot(a[0]-left[0],a[1]-left[1])<=2,hint);
    assert.ok(Math.hypot(b[0]-right[0],b[1]-right[1])<=2,hint);
    for(const [,y] of g.wheels)assert.ok(y>=0&&y<h, hint);
    const angle=([x,y],[u,v])=>Math.atan2(v-y,u-x)*180/Math.PI;
    assert.ok(Math.abs(angle(a,b)-angle(left,right))<=.5,hint);
    if(t===-21)assert.ok(Math.abs(g.x+5.5*g.pitch-w/2)<.01,hint);
  }
  const entry=Array.from({length:10},(_,j)=>trainPose(34+j,w,h).x);
  assert.ok(entry[0]>w);
  for(let j=2;j<10;j++)assert.ok(Math.abs(entry[j]-2*entry[j-1]+entry[j-2])<.001);
}
console.log('6 frames per region, rehearsal and wheel contact at 0.1s intervals OK');
console.log('All tests passed');
