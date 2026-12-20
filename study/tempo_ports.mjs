import {readFileSync} from 'node:fs';
import assert from 'node:assert/strict';
import {Tempo,delay} from '../tempo.mjs';
const read=path=>JSON.parse(readFileSync(path,'utf8'));
const model=new Tempo(read('models/tempo.json'));
const rows=read('study/tempo/vectors.json');
for(const [v,target,extra] of rows) {
  const actual=model.target(v);
  assert.ok(Math.abs(actual-target)<1e-7 && Math.abs(delay(actual,.095067)-extra)<1e-7,JSON.stringify(v));
}
assert.throws(()=>model.target({...rows[0][0],u:1}));
assert.throws(()=>delay(Infinity,.1));
const samples=[];
let sum;
for(let r=0;r<6;r++) {
  sum=0;
  const start=process.cpuUsage();
  for(let i=0;i<30000;i++) sum+=delay(model.target(rows[i%rows.length][0]),.095067);
  const {user,system}=process.cpuUsage(start);
  if(r)samples.push((user+system)/30000);
}
console.log(rows.length,'JS CPU microseconds',samples.sort((a,b)=>a-b)[2],sum);
