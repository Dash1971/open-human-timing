function plotTime(c,compare){
  const series=data.timeline.filter(r=>r.control===c&&r.model==='v3');
  const high=compare?'model_p50':'human_p90';
  const top=Math.ceil(Math.max(...series.flatMap(r=>[+r[high],+r.human_p50]))*2)/2;
  const x=i=>70+i*74, y=v=>122-106*v/top;
  const points=k=>series.map((r,i)=>x(i)+','+y(r[k])).join(' ');
  const path=(k,color,dash)=>'<polyline fill="none" stroke="'+color+'" stroke-width="3" stroke-dasharray="'+dash+'" points="'+points(k)+'"/>'+series.map((r,i)=>'<circle cx="'+x(i)+'" cy="'+y(r[k])+'" r="3.5" fill="'+color+'"><title>'+r.first+'–'+r.last+' · '+num(r[k],2)+' s</title></circle>').join('');
  const desc=compare?'Human and simulated median times':'Human median with 10th to 90th percentile band';
  return '<div class="scroll"><svg viewBox="0 0 770 153" role="img" aria-label="'+desc+' for '+tc(c)+'" fill="#49616a" font-size="13">'+
  [0,top/2,top].map(v=>'<text x="50" y="'+(y(v)+4)+'" text-anchor="end">'+num(v,2)+'s</text><path stroke="#ccd7d6" d="M56 '+y(v)+'h707"/>').join('')+
  (compare?path(high,'#315baf','7 4'):'<polygon fill="#bce4d9" fill-opacity=".75" points="'+points('human_p90')+' '+points('human_p10').split(' ').reverse().join(' ')+'"/>')+
  path('human_p50','#007760','none')+series.map((r,i)=>'<text x="'+x(i)+'" y="144" text-anchor="middle">'+r.first+'–'+r.last+'</text>').join('')+'</svg></div>';
}
