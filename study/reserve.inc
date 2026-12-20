<style>
#rates .bar,#curve .bar{height:6px;margin:2px 0}
#rates th:last-child,#rates td:last-child{width:26%}
#rates td{padding-top:5px;padding-bottom:5px}
.tint{font-weight:650;color:var(--blue)}
#mix td:nth-last-child(-n+5){text-align:center}
#mix td{border-right:2px solid var(--paper)}
#mix th{text-align:center}
#mix th:first-child{text-align:left}
#errors td{padding:5px}
.small{font-size:14px}
#dots{background:linear-gradient(#edf6f2,#fffdfa);border:1px solid #d5e0dd;border-radius:6px}
#dots svg{min-width:0}
#under .line{grid-template-columns:100px auto 130px}
@media(max-width:540px){#under .line{grid-template-columns:59px auto 110px}}
@media print {
  @page{size:880px 1244px}
  article:last-of-type .plot{margin:9px 0}
  article:last-of-type h2{margin-top:14px}
  article{height:1243px}
  h1{font-size:39px}
  #rates td,#errors td,td{padding-top:3px;padding-bottom:3px}
  p{font-size:15px}
  .sub{font-size:13px}
}
</style>
<article>
<div class="cap">01 &nbsp; / &nbsp; Clock policy</div>
<h1>When the clock runs out</h1>
<p class="lead">With a reserve, the timing model shortens a think to save the last 100 milliseconds. We let the same players finish thinking, even if the clock ran out first.</p>
<div class="tiles" id="headline"></div>
<h2>Games where either side ran out of time</h2>
<div class="legend"><span><i></i>Humans</span><span><i style="background:var(--gold)"></i>Keep 100 ms</span><span><i style="background:var(--blue)"></i>Allow expiry</span><span>Bars share a 0–60% scale</span></div>
<div id="rates" class="plot"></div>
<p class="sub">We replayed the same positions with the same v2 timing draws. The first flag ends the game. We include the final decision left unfinished by a human flag. Games that survive the recorded line count as unflagged.</p>
<div class="note" id="summary"></div>
<h2>Why increment games change so much</h2>
<p>At 145 ms for processing and submission, even a one-second increment covers the next move if the bot keeps shortening its thinks. Without increment, the same bot can still run out on its next turn.</p>
<p class="sub">Public rated standard games from twelve Lichess archive windows in 2025. Every control gets equal weight in the comparison of errors. This sample does not reflect the site’s mix of controls.</p>
</article>
<article>
<div class="cap">02 &nbsp; / &nbsp; Who flags?</div>
<h1>Who runs out of time?</h1>
<p class="lead">Each cell shows one player’s chance of running out of time against an equal mix of all five speeds. The human column counts one side too. It is half the human game rate.</p>
<div id="mix"></div>
<p class="sub">Darker blue means more flags. Each personality plays both colors against every other personality. The model uses the same speed setting from the first move to the last.</p>
<div class="row"><h2>What about playing a human?</h2><select aria-label="Control for opponent and pace" id="speed"></select></div>
<div id="solo"></div>
<p class="sub">We replaced one player’s timing and kept the other’s actual clock. The line still ends at the last recorded decision. The opponent can flag first. Neither player gets new moves in this comparison.</p>
<h2>Comparing players who actually moved at similar speeds</h2>
<div id="pace"></div>
<p class="sub">Both sides must finish move 16. We group them by time already spent using the same cutoffs from earlier games. These groups can mix several personalities. Small human counts make individual comparisons imprecise.</p>
</article>
<article>
<div class="cap">03 &nbsp; / &nbsp; Timing and variance</div>
<h1>Does it still play at a human pace?</h1>
<p>Each number is the change in error after removing the cap. Negative means closer to the human distribution. We flagged increases above 10 ms for move timing or spread, or 150 ms for remaining clocks.</p>
<div id="errors"></div>
<p class="sub">For move times we compare corresponding percentiles and the standard deviation of completed moves, giving each game phase equal weight. We use actual human clocks for these tests. The last column compares simulated clocks with human clocks at moves 10, 16 and 26.</p>
<div class="note" id="pass"></div>
<div class="row"><h2>Through the whole game</h2><select aria-label="Control for timing" id="timing"></select></div>
<div id="phases"></div>
<p class="sub">Mean ± standard deviation in seconds. Both bots use their own remaining time, including earlier decisions. Only moves completed before the first flag count. Early endings change which moves survive.</p>
<div id="detail"></div>
<p class="sub">The two distributions can give different answers. On the actual human clock, we isolate how long a decision takes. On a simulated clock, we also see how early the game ends.</p>
</article>
<article>
<div class="cap">04 &nbsp; / &nbsp; Sensitivity checks</div>
<h1>What the last move can hide</h1>
<div class="row"><b>Games ending on time</b><select aria-label="Control for sensitivity" id="end"></select></div>
<p class="small">The human game ends at a flag. A surviving bot might have flagged a few moves later. We sampled one legal Maia continuation per human flag and checked it at several lengths.</p>
<div id="dots"></div>
<div class="legend"><span><i></i>Human benchmark</span><span><i style="background:var(--blue)"></i>v2 without reserve</span><span id="trial"></span></div>
<div id="horizons"></div>
<p class="sub">Columns count extra moves per side. Lines stop earlier for board endings, threefold repetition or the fifty-move rule. There is no resignation model. These scenarios show sensitivity to extra play. None is a prediction of the actual continuation.</p>
<h2>Does setting the reserve to zero work?</h2>
<div id="floor" class="note warn"></div>
<h2>Slower devices</h2>
<div id="cost"></div>
<p class="sub">Processing time per move, plus 50 ms to submit. Inference is part of the desired duration. The two slower cases are stress tests. A real device can have variable delays, clock rounding and lag compensation.</p>
<div id="limits" class="small"></div>
</article>
<article>
<div class="cap">05 &nbsp; / &nbsp; Why 1+1 still differs</div>
<h1>Fast starters rarely get into trouble</h1>
<p class="lead">Removing the cap closes over half the 1+1 gap. The extra delay helps some players and hurts others.</p>
<div id="focus" class="tiles"></div>
<h2>Who starts a later turn with under five seconds?</h2>
<div class="legend"><span><i></i>Humans</span><span><i style="background:var(--blue)"></i>Uncapped v2</span><span>Grouped by actual pace through move 16</span></div>
<div id="under" class="plot"></div>
<p class="sub">Among the fastest starters, 9 of 56 humans reached this point. Only 1 in 100 simulated players did.</p>
<h2>Who actually flags after move 16?</h2>
<div id="later"></div>
<p class="sub">+50 extends the uncapped replay after human flags. The trial keeps the original length and adds up to 600 ms below six seconds on non-forced turns from move 17.</p>
<div class="note warn">The extra delay pushes the slowest group 14 points above humans. Even long continuations barely change the fastest group.</div>
<h2>Does the extra thinking time help?</h2>
<div id="profile"></div>
<p class="sub">Errors in milliseconds. The trial improves the move distribution but increases spread error by 1.5 ms over uncapped v2.</p>
</article>
<script>
const main=data.overview.filter(r=>r.policy==='v2');
const overview=c=>main.find(r=>r.control===c);
const subset=(key,c,m='natural',policy='v2')=>data[key].filter(r=>r.control===c&&r.mode===m&&r.policy===policy);
const metric=(c,m='natural')=>subset('metrics',c,m)[0];
const sum=a=>a.reduce((x,y)=>x+(+y),0);
const avg=a=>sum(a)/a.length;
const pretty=s=>s[0].toUpperCase()+s.slice(1).replace('-',' ');
const blue=x=>'<span class="tint">'+x+'</span>';
const err=k=>avg(main.map(r=>Math.abs(r[k]-r.human)))*100;
const chart=(v,color)=>bar(v,.6,color);
const n=sum(main.map(r=>r.games));
$('headline').innerHTML=tile('Human games',count(n),count(sum(main.map(r=>r.flags)))+' confirmed flags')+tile('Replays per policy',count(n*100),'25 pairings × 4 draws')+tile('Mean absolute gap',num(err('protected'))+' → '+num(err('natural')),'percentage points');
$('rates').innerHTML=tab(['Clock','Games','Human','Keep 100 ms','Allow expiry','Share of games'],main.map(r=>[tc(r.control),r.games,'<b>'+pct(r.human)+'</b>','<span class="gold">'+pct(r.protected)+'</span>',blue(pct(r.natural)),chart(r.human,'sea')+chart(r.protected,'gold')+chart(r.natural,'blue')]));
$('summary').innerHTML='<b>'+main.filter(r=>r.gain>0).length+' of 11 controls moved closer to humans.</b> The 95% interval for improvement stays above zero in '+main.filter(r=>r.gain_lo>0).length+'. With the reserve, none of the seven increment controls produced a flag at the reference cost.';
$('mix').innerHTML=tab(['Clock','Human','Very fast','Fast','Normal','Slow','Very slow'],controls.map(c=>[tc(c),'<b>'+pct(overview(c).human/2)+'</b>',...subset('personalities',c).map(r=>pct(r.own_flag))]));
document.querySelectorAll('#mix tbody tr').forEach((tr,j)=>subset('personalities',controls[j]).forEach((r,i)=>{
 const cell=tr.children[i+2], a=Math.min(1,+r.own_flag*2);
 cell.style.background='rgba(27,78,151,'+(.035+.965*a)+')';if(a>.58)cell.style.color='white';
}));
picker('speed',controls,'60+1',c=>{
 const rows=subset('one-side',c),old=subset('one-side',c,'protected');
 $('solo').innerHTML=tab(['Bot setting','Bot with reserve','Bot without','Human facing uncapped bot'],rows.map((r,i)=>[pretty(r.style),pct(old[i].bot_expiry),blue(pct(r.bot_expiry)),pct(r.human_opponent_expiry)]));
 const rate=x=>x===''?'—':pct(x);
 $('pace').innerHTML=tab(['Observed pace','Time spent','Human flags','Human rate','Simulated rate'],subset('pace',c).map(r=>[pretty(r.pace),r.upper_seconds?num(r.lower_seconds,1)+'–'+num(r.upper_seconds,1)+' s':'> '+num(r.lower_seconds,1)+' s',r.human_flags+' / '+r.human_sides,rate(r.human_rate),blue(rate(r.simulated_rate))]));
});
const scores=['w1','sd_error','clock_w1'];
const delta=(c,k)=>(metric(c)[k]-metric(c,'protected')[k])*1000;
const fails=c=>scores.some(k=>delta(c,k)>(k==='clock_w1'?150:10));
const diff=(d,limit)=>(d>limit?'<strong class="gold">':'<span>')+(d>0?'+':'')+num(d,1)+(d>limit?' *</strong>':'</span>');
$('errors').innerHTML=tab(['Clock','Move distribution · ms','Spread · ms','Clock distribution · ms'],controls.map(c=>[tc(c),...scores.map(k=>diff(delta(c,k),k==='clock_w1'?150:10))]));
const misses=controls.filter(fails);
$('pass').innerHTML='<b>'+(11-misses.length)+' of 11 controls stayed inside all three tolerances.</b> '+(misses.length?'An asterisk marks a miss. Check '+misses.map(tc).join(', ')+'. ':'')+'These cutoffs measure changes from the previous model. Large errors can remain even when the change is small.';
picker('timing',controls,'60+1',c=>{
 const pair=(r,k)=>num(r[k+'_mean'],2)+' ± '+num(r[k+'_sd'],2);
 $('phases').innerHTML=tab(['Phase','Human','Keep 100 ms','Allow expiry'],subset('phases',c).map((r,i)=>[r.phase,pair(r,'human'),pair(subset('phases',c,'protected')[i],'live'),blue(pair(r,'live'))]));
 const a=metric(c,'protected'),b=metric(c);
 $('detail').innerHTML=tab(['Error on simulated paths','Keep 100 ms','Allow expiry'],[['Move distribution',num(a.path_w1*1000)+' ms',num(b.path_w1*1000)+' ms'],['Spread',num(a.path_sd_error*1000)+' ms',num(b.path_sd_error*1000)+' ms']]);
});
picker('end',controls,'60+1',c=>{
 const r=overview(c),h=subset('horizons',c),z=subset('horizons',c,'natural','pressure');
 $('trial').innerHTML=z.length?'<i style="background:var(--gold)"></i>Plus earlier pressure adjustment':'';
 const top=Math.max(.05,Math.ceil(Math.max(+r.human,...h.concat(z).map(t=>+t.game_rate))*20)/20);
 const x=i=>66+128*i, y=p=>162-138*p/top;
 const stroke=(d,col)=>'<polyline points="'+d.map((t,i)=>x(i)+','+y(t.game_rate)).join(' ')+'" fill="none" stroke="'+col+'" stroke-width="3"/>'+d.map((t,i)=>'<circle cx="'+x(i)+'" cy="'+y(t.game_rate)+'" r="5" fill="'+col+'"/>').join('');
 $('dots').innerHTML='<svg viewBox="0 0 770 204" aria-hidden="true" style="font-size:15px;fill:var(--grey)">'+[0,top/2,top].map(p=>'<path d="M60 '+y(p)+'h660" stroke="#cbdad6"/><text x="48" y="'+(y(p)+5)+'" text-anchor="end">'+num(p*100,p*100%1===0?0:1)+'%</text>').join('')+'<path stroke="var(--sea)" stroke-dasharray="7 5" stroke-width="2" d="M60 '+y(r.human)+'h660"/>'+stroke(h,'var(--blue)')+stroke(z,'var(--gold)')+h.map((t,i)=>'<text text-anchor="middle" x="'+x(i)+'" y="190">'+(i?'+'+t.extra_moves:'Fixed')+'</text>').join('')+'</svg>';
 const series=[['Human',...h.map(t=>pct(t.human))],['v2',...h.map(t=>blue(pct(t.game_rate)))]];
 if(z.length)series.push(['Pressure trial',...z.map(t=>pct(t.game_rate))]);
 $('horizons').innerHTML=tab(['Line','Fixed','+2','+5','+10','+20','+50'],series);
 $('floor').innerHTML='Clipping a think to the exact clock limit still flags at equality. Rounding the extra wait down to whole milliseconds can save the player. With rounding in '+tc(c)+', clipping to zero reserve gave <b>'+pct(r.clipped_floor_ms)+'</b> flags. Letting the think run gave <b>'+pct(r.natural_floor_ms)+'</b>.';
 const rates=(m,v)=>avg(subset('latency',c,m).filter(t=>+t.processing===v).map(t=>+t.side_flag))*2;
 $('cost').innerHTML=tab(['Processing','Keep 100 ms','Allow expiry','Human reference'],[.095067,.5,1].map(v=>[num(v*1000,0)+' ms',pct(rates('protected',v)),blue(pct(rates('natural',v))),pct(r.human)]));
 const late=subset('expiry',c).filter(t=>+t.min_seconds>=30);
 $('limits').innerHTML='<b>Before time trouble.</b> In '+tc(c)+', '+pct(sum(late.map(t=>t.simulated_flags))/late[0].simulations)+' of v2 replays without a reserve flagged on a turn starting with at least 30 seconds left. The human figure was '+pct(sum(late.map(t=>t.human_flags))/r.games)+' ('+sum(late.map(t=>t.human_flags))+' games).';
});
const focus=overview('60+1'),test=data.overview.find(r=>r.control==='60+1'&&r.policy==='pressure');
$('focus').innerHTML=tile('Humans',pct(focus.human),'67 of 152 games')+tile('Allow expiry',pct(focus.natural),'v2 with no cap')+tile('Pressure trial',pct(test.natural),'No cap and extra time');
const pace=subset('pace','60+1'),late=subset('pace','60+1','natural','pressure');
$('under').innerHTML=pace.map(r=>line(pretty(r.pace),100*r.human_reached_under5/r.human_sides,100*r.simulated_reached_under5/r.simulated_sides,65)).join('');
$('under').querySelectorAll('.line div:last-child').forEach(el=>el.innerHTML=el.innerHTML.replaceAll('</b>','%</b>'));
$('later').innerHTML=tab(['Actual pace','Human count','Human','Allow expiry','+50','Pressure trial'],pace.map((r,i)=>[pretty(r.pace),r.human_flags+' / '+r.human_sides,'<b>'+pct(r.human_rate)+'</b>',blue(pct(r.simulated_rate)),pct(r.simulated_rate50),pct(late[i].simulated_rate)]));
$('profile').innerHTML=tab(['1+1 error','Move distribution','Spread','Clock distribution'],[['Keep 100 ms',metric('60+1','protected')],['Allow expiry',metric('60+1')],['Pressure trial',subset('metrics','60+1','natural','pressure')[0]]].map(([title,r])=>[title,...scores.map(k=>num(1000*r[k]))]));
finish('Clock reserve');
</script>
