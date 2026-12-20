// Open Human Timing · Tempo v1. All times in seconds. No engine, file or package dependency.
export const styles = ['very-fast','fast','normal','slow','very-slow'];

function upper(xs,x) {
  let low=0,high=xs.length;
  while(low<high){
    const mid=(low+high)>>>1;
    if(xs[mid]<=x) low=mid+1;
    else high=mid;
  }
  return low;
}

function index(xs,x) {
  if(x<=xs[0]) return 0;
  if(x>=xs[xs.length-1]) return xs.length-1;
  const i=upper(xs,x)-1;
  return i+(x-xs[i])/(xs[i+1]-xs[i]);
}
function mix(row,x) {
  const i=Math.min(Math.floor(x),row.length-2);
  return row[i]+(x-i)*(row[i+1]-row[i]);
}

export class Tempo {
  constructor(table){
    if(table.version!==3) throw new RangeError('Unsupported table schema');
    this.table=table;
    this.controls=Object.keys(table.rules).map(key=>{
      const [base,inc]=key.split('+').map(Number);
      return {key,duration:base+40*inc,inc};
    });
  }
  // Draw game once per side, block every five timed moves and u for every decision.
  target({base,inc,left,ply,material,legal,entropy=null,style='normal',game,block,u}) {
    const speed=styles.indexOf(style);
    if(![base,inc,left,material,u,game,block].every(x=>Number.isFinite(x)&&x>=0)||
       speed<0||base<=0||Math.max(u,game,block)>=1||!Number.isInteger(ply)||ply<0||
       !Number.isInteger(legal)||legal<1||(entropy!==null&&(!Number.isFinite(entropy)||entropy<0)))
       throw new RangeError('Invalid turn');
    if(ply<2||!left) return 0;
    const t=this.table,duration=base+40*inc,unit=duration/40;
    let best=Infinity,key;
    for(const c of this.controls) {
      const dist=Math.abs(Math.log(duration/c.duration))+((inc===0)!==(c.inc===0)?.35:0);
      if(dist<best){best=dist; key=c.key;}
    }
    const v=t.rules[key], phase=ply<20?0:material<=8?2:1;
    const stage=phase===2?5:ply<10?0:ply<20?1:ply<32?2:ply<50?3:4;
    const h=legal===1?0:entropy===null?4:entropy<.9?1:entropy<2.1?2:3;
    const a=v[phase===0?0:1],d=v[2+phase];
    const normal=x=>index(t.probs,x)*.04-4;
    const z=a*normal((speed+game)/5)+d*normal(block)+Math.sqrt(1-a*a-d*d)*normal(u);
    const p=mix(t.probs,Math.min(200,Math.max(0,(z+4)*25)));
    const curve=t.position[phase*5+h],i=upper(curve,p),lo=i?curve[i-1]:0;
    const rank=(i+(p-lo)/(curve[i]-lo))/32;
    const k=left<2*unit?0:left<5*unit?1:left<13*unit?2:3;
    const scale=unit*Math.min(1,(left+3.5*inc+.25*unit)/(12*unit))**.55;
    const fade=legal===1?0:Math.min(1,Math.max(0,(4-left/unit)/2));
    return mix(t.times[key][4*stage+k],index(t.quantiles,rank))*scale*v[5]*
           (ply>=32?v[7]:1)*(1+(v[6]-1)*fade);
  }
}

// Allow real clock expiry. Caller cancels pending work on a turn change or flag.
export function delay(target,elapsed,submit=.05){
  if(![target,elapsed,submit].every(x=>Number.isFinite(x)&&x>=0)) throw new RangeError('Invalid duration');
  return Math.max(0,target-elapsed-submit);
}
