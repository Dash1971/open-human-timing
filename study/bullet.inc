<article>
<div class="cap">01 &nbsp; / &nbsp; Bullet follow-up</div>
<h1>What changes in the last six seconds?</h1>
<p class="lead">On 152 new 1+1 games, giving Maia slightly more thinking time near zero closed about half the gap in flag rates. Timing through move 16 stayed identical.</p>
<div class="tiles" id="headline"></div>
<h2>How often either player ran out of time</h2>
<div class="legend"><span><i></i>Human games</span><span><i style="background:var(--blue)"></i>Revised timing</span><span>Fixed human lines, no time reserve</span></div>
<div id="compare" class="plot"></div>
<div id="outcomes"></div>
<p class="sub">Gap closed is the reduction in absolute error, in percentage points. The range resamples whole games 10,000 times. Only 1+1 was the primary test. A range spanning zero means the gain is uncertain.</p>
<div class="note">With 1+1 the model predicted too many snap replies. Below eight seconds, humans averaged 1.36 seconds per completed move. The previous model averaged 1.11 seconds. The trial reached 1.33 seconds.</div>
<h2>What the correction does</h2>
<p>Starting on move 17, a 1+1 player with less than six seconds gets up to 600 ms of extra thinking time. The increase fades near six seconds and shrinks for very quick replies. Forced moves keep their original timing. No game is selected to lose.</p>
<p class="sub">We chose the three adjustments on 360 earlier records. We then tested 392 different games sampled across 2025, with 100 timing simulations per game and equal representation for all five speeds.</p>
</article>
<article>
<div class="cap">02 &nbsp; / &nbsp; Checking the trade-offs</div>
<h1>Does the pace still feel human?</h1>
<div class="row"><b>Timing errors in seconds</b><select aria-label="Control for timing checks" id="pick"></select></div>
<div class="legend"><span><i></i>Original v2</span><span><i style="background:var(--blue)"></i>Trial</span><span>Smaller errors are better</span></div>
<div id="scores" class="plot"></div>
<p class="sub">Distribution error measures the typical distance between corresponding percentiles. Spread error measures the difference in standard deviations. Both average the opening, middlegame and endgame equally. The last row looks only at turns starting below eight seconds.</p>
<div id="timing"></div>
<div id="delta" class="note"></div>
<h2>Which players flagged?</h2>
<div id="personalities"></div>
<p class="sub">This is one side’s chance of flagging against an equal mix of opponent speeds. Earlier percentages count either player. The styles are simulated settings. We did not assign permanent speed labels to the human accounts.</p>
<h2>How often was the clock at risk?</h2>
<div id="danger"></div>
<p class="sub">We tested each human decision on its real clock, including the final unplayed turn after a clock loss. Expected expiry counts sum the chance at each decision. They can exceed one per game. Agreement in total can conceal differences between clock bands.</p>
</article>
<article>
<div class="cap">03 &nbsp; / &nbsp; Why the endpoint matters</div>
<h1>What if the game had continued?</h1>
<p class="lead">A human who runs out of time leaves no record of the following moves. A bot that still has time gets no further chances to flag in a fixed replay.</p>
<div class="row"><b>Games with a flag, by extra moves per side</b><select aria-label="Control for continuations" id="horizon"></select></div>
<div class="legend"><span><i></i>Original v2</span><span><i style="background:var(--blue)"></i>Trial</span><span id="reference"></span></div>
<div class="scroll" id="sensitivity"></div>
<p class="sub">Only the 166 human clock losses get extra play. Each has one sampled Maia continuation, shared by both models. We stop at a board result, a draw rule or the simulation limit. We cannot predict resignation or how humans would have played. This is a sensitivity check.</p>
<div id="change" class="note"></div>
<h2>What if we keep a clock reserve?</h2>
<div id="guard"></div>
<p class="sub">Fixed replay flag rates for the trial with 50 ms submission added to each processing cost. The reserve limits voluntary waiting to keep 100 ms left. If the processor alone runs too slowly, the clock can still expire.</p>
<p>At normal processing speeds a one-second increment replenishes more time than the cost of sending the next move. With the reserve enabled, the model cannot reproduce human flag rates in these increment games.</p>
<p class="sub"><a href="https://github.com/Dash1971/open-human-timing/tree/codex/clock-ceiling-experiment/study/bullet">Read the methods, download the data and reproduce the tests ↗</a></p>
</article>
<script>
const all=data.paired, rows=data.summary, get=(c,p,g=0,cost=.095067)=>rows.find(x=>x.control===c&&x.policy===p&&+x.guard===g&&+x.processing===cost);
const b=all.find(x=>x.control==='60+1'), opts=all.map(r=>r.control);
$('headline').innerHTML=tile('Human 1+1',pct(b.human),'67 of 152 games')+tile('Original v2',pct(b.v2),'Fixed replays')+tile('Trial',pct(b.trial),'Fixed replays');
$('compare').innerHTML=all.map(r=>line(tc(r.control),100*r.human,100*r.trial,60)).join('');
$('outcomes').innerHTML=tab(['Control','Games','Human','v2','Trial','Gap closed (95% range)'],all.map(r=>[tc(r.control),r.n,pct(r.human),pct(r.v2),pct(r.trial),num(r.gain*100)+' ('+num(r.gain_lo*100)+' to '+num(r.gain_hi*100)+')']));
picker('pick',opts,'60+1',c=>{
 const a=get(c,'v2'), z=get(c,'trial'), sub=(p,lo,hi)=>data.pressure.find(r=>r.control===c&&r.policy===p&&r.from_s==lo&&r.below_s==hi);
 const fields=[['Distribution',a.w1,z.w1],['Spread',a.sd_error,z.sd_error],['Below 8s',sub('v2',0,8).w1,sub('trial',0,8).w1]];
 $('scores').innerHTML=fields.map(([name,x,y])=>line(name,x,y,.35,3)).join('');
 const phases=data.phases.filter(x=>x.control===c&&x.policy==='trial');
 $('timing').innerHTML=tab(['Mean / SD (s)','Human','Original v2','Trial'],phases.map(r=>{let prev=data.phases.find(x=>x.control===c&&x.phase===r.phase&&x.policy==='v2');return [r.phase,num(r.human_mean,2)+' / '+num(r.human_sd,2),num(prev.bot_mean,2)+' / '+num(prev.bot_sd,2),num(r.bot_mean,2)+' / '+num(r.bot_sd,2)]}));
 $('delta').textContent='The change in spread error was '+num(1000*(z.sd_error-a.sd_error))+' ms. Average error in the distribution of time left at moves 10, 16 and 26 went from '+num(a.clock_w1,3)+' to '+num(z.clock_w1,3)+' seconds.';
 $('personalities').innerHTML=tab(['Side','Very fast','Fast','Normal','Slow','Very slow'],['v2','trial'].map(p=>[p==='v2'?'Original':'Trial',...data.styles.filter(r=>r.control===c&&r.policy===p).map(r=>pct(r.side_flag_rate))]));
 $('danger').innerHTML=tab(['Time left','Decisions','Human flags','v2 expected','Trial expected'],[[0,5],[5,8],[8,300]].map(([l,h],i)=>{let a=sub('v2',l,h);return [['Under 5s','5 to <8s','8s or more'][i],count(a.decisions),a.human_flags,num(a.expected_flags),num(sub('trial',l,h).expected_flags)]}));
});
picker('horizon',opts,'60+1',c=>{
 const r=all.find(r=>r.control===c), sub=p=>data.continuation.filter(x=>x.control===c&&x.policy===p&&+x.guard===0);
 $('reference').textContent='Dashed line · Human '+pct(r.human);
 const x=i=>75+122*i,y=n=>237-260*n;
 const labels=[0,2,5,10,20,50];
 let svg='<svg viewBox="0 0 750 288" role="img" aria-label="Fraction of games ending in a flag at six continuation lengths"><g font-family="sans-serif" font-size="14">'+[0,.2,.4,.6,.8].map(n=>'<path d="M51 '+y(n)+'H720" stroke="#ccd7d6"/><text x="44" y="'+(y(n)+5)+'" text-anchor="end">'+Math.round(n*100)+'%</text>').join('')+'<path d="M51 '+y(r.human)+'H720" stroke="#142f38" stroke-dasharray="6 5"/>';
 for(const [p,col,offset] of [['v2','#007760',21],['trial','#315baf',-11]]){
 const points=sub(p);
 svg+='<polyline fill="none" stroke="'+col+'" stroke-width="3" points="'+points.map((v,i)=>x(i)+','+y(v.bot_flag)).join(' ')+'"/>'+points.map((v,i)=>'<circle cx="'+x(i)+'" cy="'+y(v.bot_flag)+'" r="4" fill="'+col+'"/><text text-anchor="middle" style="paint-order:stroke;stroke:#fffdfa;stroke-width:4px" x="'+x(i)+'" y="'+(y(v.bot_flag)+offset)+'" fill="'+col+'">'+pct(v.bot_flag)+'</text>').join('');}
 $('sensitivity').innerHTML=svg+labels.map((v,i)=>'<text text-anchor="middle" x="'+x(i)+'" y="267">'+(v?'+'+v:'Fixed')+'</text>').join('')+'</g></svg>';
 $('change').textContent='For '+tc(c)+', allowing up to ten more moves per side changed the trial’s flag rate from '+pct(r.trial)+' to '+pct(sub('trial')[3].bot_flag)+'. The exact outcome depends on how long the game would have lasted.';
 $('guard').innerHTML=tab(['Processing','No reserve','100 ms reserve'],[.095067,.5,1].map(t=>[Math.round(t*1000)+' ms',pct(get(c,'trial',0,t).bot_flag),pct(get(c,'trial',1,t).bot_flag)]));
});
finish('Bullet')
</script>
