import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
const html=readFileSync(new URL('../index.html',import.meta.url),'utf8');
const core=html.split('/*CORE-BEGIN*/')[1].split('/*CORE-END*/')[0];
const {cities,route,journey,stateAt,newYearInstant,offsetAt,countdown,minutes,findPlace,search,calibrate,countdownCue,BLACKOUT,phase,approachProgress,passengerCount,greeting,stories,closeTravel,windowPos,trainLength,motionEvents,S,speedAt}=
  Function(core+'\nreturn {cities,route,journey,stateAt,newYearInstant,offsetAt,countdown,minutes,findPlace,search,calibrate,countdownCue,BLACKOUT,phase,approachProgress,passengerCount,greeting,stories,closeTravel,windowPos,trainLength,motionEvents,S,speedAt}')();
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
  const depart=Date.UTC(year-1,11,22),first=Date.UTC(year-1,11,31,10),last=Date.UTC(year,0,1,12);
  const stops=route(year,sh),events=motionEvents(year,stops);
  for(const [ms,name] of [[depart-1,'returning'],[depart,'approach'],[first-1,'approach'],[first,'running'],[last-1,'running'],[last,'done'],[Date.UTC(year,0,8),'returning']])
    assert.equal(phase(ms,year),name);
  assert.equal(approachProgress(depart,year),0);
  assert.equal(approachProgress((depart+first)/2,year),.5);
  assert.equal(approachProgress(first,year),1);
  assert.equal(speedAt(depart,events),0);
  assert.equal(speedAt(depart+12000,events),90);
  for(const s of stops){
    assert.equal(speedAt(s.instant,events),0);
    const restart=s.mine?38000:14000;
    assert.equal(speedAt(s.instant+restart,events),0);
    assert.equal(speedAt(s.instant+restart+12000,events),90);
    assert.equal(S(s.instant,events),S(s.instant+restart,events));
  }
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
  const jan8=Date.UTC(year,0,8);
  assert.equal(S(jan8,events),S(jan8,motionEvents(year+1,route(year+1,sh))));
  const full=passengerCount(stops.length);
  assert.equal(passengerCount(0),full/2);
  for(let j=1;j<=stops.length;j++)assert.ok(passengerCount(j)>passengerCount(j-1));
  assert.equal(passengerCount(90),full);
}
assert.equal(greeting(9.999),null);
assert.equal(greeting(10).lang,'en');
assert.equal(greeting(11.899).lang,'en');
assert.equal(greeting(11.9).lang,'ja');
assert.equal(greeting(15.7).lang,'ar');
assert.equal(greeting(29.999).lang,'tr');
assert.deepEqual(greeting(29.999).companion,['id','Selamat Tahun Baru']);
assert.equal(new Set(stories.flat()).size,18);
for(const lineup of stories)assert.equal(new Set(lineup).size,12);
for(const span of [4.45,844/(390*.46),1.65]){
  const travel=t=>closeTravel(t,span,span<2);
  assert.equal(travel(8),0);
  assert.ok(travel(33)>span+trainLength);
  const dwell=new Array(12).fill(0);
  for(let k=800;k<3300;k++){
    const d=travel(k/100);
    assert.ok(d<travel((k+1)/100));
    for(let j=0;j<12;j++){
      const left=span+windowPos(j)-d;
      if(left+.95>0&&left+.05<span)dwell[j]++;
    }
  }
  if(span>4)assert.ok(Math.min(...dwell)>=600,JSON.stringify(dwell));
  assert.ok(travel(28)-travel(11)>=8);
}
assert.equal(greeting(30),null);
console.log('All tests passed');
