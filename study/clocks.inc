<style>
@media print{@page{size:880px 1244px}article{height:1243px}h1{font-size:41px}td{padding:5px}p{font-size:15px}.sub{font-size:13px}}
@media(max-width:660px){.tiles{grid-template-columns:1fr}.tiles>div{display:grid;grid-template-columns:1fr 1fr;align-items:center}.tiles strong{text-align:right;grid-row:1/3;grid-column:2}.tiles small{grid-column:1}.row{flex-wrap:wrap}}
label{font-size:14px;font-weight:600}select{margin-left:5px}
.track{height:18px;position:relative;background:#e7edeb;border-radius:3px;min-width:110px}
.track span{position:absolute;top:3px;height:12px;background:var(--ice);border-radius:2px}
.track i{position:absolute;top:0;width:3px;height:18px;background:var(--sea)}
.track em{position:absolute;top:5px;width:8px;height:8px;border-radius:50%;background:var(--gold);transform:translateX(-50%)}
.trace{display:grid;grid-template-columns:105px 1fr 72px;align-items:center;font-size:14px;gap:10px;margin:12px 0}.trace b:last-child{text-align:right}
</style>
<article>
<div class="cap">01 &nbsp; / &nbsp; Time trouble</div>
<h1>Where the seconds go</h1>
<p class="lead">In one-minute chess the clock decides more than half the games in our survey. With fifteen minutes and ten seconds added each move, it decides about one in twenty-five.</p>
<div id="pools" class="tiles"></div>
<h2>How often does a game end on the clock?</h2>
<p class="sub">First estimate from 86,448 games. The second column of rates uses 3,360 games with detailed clocks. The last two columns count games that reached five seconds before increment or ended by disconnect.</p>
<div id="flags"></div>
<p class="note">A “time forfeit” in a game file can also mean a disconnect. For the survey we checked 1,669 endings and estimated the split. For the detailed sample we checked individual outcomes. Each game counts once, whichever player flagged.</p>
<h2>Why keep two samples?</h2>
<p>The survey reflects a mix of popular clocks. The detailed sample deliberately includes rarer controls. Only 17 survey games used 5+2, so its estimate is particularly fragile. Neither sample represents every Lichess player.</p>
<p class="sub">Source · <a href="https://database.lichess.org/">Lichess open database</a>, rated standard games. The detailed sample excludes bots, ratings outside 600–2600 and games shorter than 12 plies. It uses the start of monthly archives, with one game per player within each collection.</p>
</article>
<article>
<div class="cap">02 &nbsp; / &nbsp; Decision time</div>
<h1>The average hides the long thinks</h1>
<p class="lead">Most moves come back quickly. A few use a large part of the clock. To reproduce human pace, a bot needs both.</p>
<div class="row"><label>Clock <select id="tc"></select></label><label>Sample <select id="year"><option value="test">2024</option><option value="fresh">2025</option><option value="development">2026</option></select></label></div>
<div id="phase"></div>
<h2>When several moves look plausible</h2>
<p>Maia assigns probabilities to legal moves. We call a position uncertain when that probability spreads across many choices. A forced reply has only one legal move. This measures choice, and can miss a deep tactic with an obvious-looking reply.</p>
<div id="choice"></div>
<p class="sub">Seconds per completed middlegame decision. The first two plies are free. Short moves can include premoves. Clock differences include any time the server charged, so they cannot isolate time spent thinking.</p>
<p class="note" id="match"></p>
<p class="sub">The comparison in green always uses the earlier 2026 sample, matched by clock, stage, remaining time band and rating band. The other charts show raw observations in the selected year. Small groups are noisy.</p>
</article>
<article>
<div class="cap">03 &nbsp; / &nbsp; Playing style</div>
<h1>Do fast starters flag less often?</h1>
<p class="lead">Measure time spent by move 16, group players from fastest to slowest within each clock, then ask which side eventually ran out of time.</p>
<label>Clock <select id="speed"></select></label>
<div id="speeds"></div>
<p class="sub">2024 games in which both sides completed 16 moves. Each row counts players. Whiskers show 95% Wilson intervals for the row proportion. Cut points come from 2026. Groups can be small, and the two players in a game are linked.</p>
<p class="note">A player may start quickly because they know the opening, or slowly because they were already in trouble. These are observed speeds in one game. They cannot establish a permanent personality.</p>
<h2>How pace changes during a game</h2>
<div id="trace"></div>
<p class="sub">Median seconds per completed move in 2024, with the middle 80% shaded. Move numbers run along the bottom. Only longer games reach the last columns.</p>
<h2>What other researchers found</h2>
<p><a href="https://pmc.ncbi.nlm.nih.gov/articles/PMC2965049/">Sigman and colleagues</a> found long tails and relationships between successive response times in online chess. We test whether a simulator preserves stretches of faster and slower play.</p>
<p><a href="https://cocosci.princeton.edu/papers/RussekThinking2025.pdf">Russek and colleagues</a> studied when extra computation pays off. Our measure of uncertainty is cheaper because it reuses Maia’s output. It cannot tell us how much extra thinking would improve a move.</p>
<p><a href="https://arxiv.org/abs/2606.04473">ChessMimic</a> explores learned timing with recent moves and clock information. We use a small lookup table to keep the timing step independent of a second network.</p>
<div class="note"><b>Design implication</b> &nbsp; Let a bot have a usual pace, a temporary change of rhythm and a fresh decision on each turn. Test the whole distribution as well as the final result.</div>
</article>
<script>
@@TIMELINE@@
const sum=(a,k)=>a.reduce((s,r)=>s+Number(r[k]),0);
const survey=c=>data.survey.find(r=>r.sample==='broad'&&r.group===c);
$('pools').innerHTML=pools.map(p=>{const r=survey(p.toLowerCase());return tile(p,pct(r.flag_pct/100),count(r.games)+' survey games')}).join('');
$('flags').innerHTML=tab(['Clock','Survey','Detailed','Share flagged','Games','≤5 sec','Disconnect'],controls.map(c=>{
 const a=data.games.filter(r=>r.control===c),n=sum(a,'games'),p=sum(a,'flags')/n;
 return [tc(c),pct(survey(c).flag_pct/100),'<b>'+pct(p)+'</b>',bar(p,.7),n,pct(sum(a,'low')/n),pct(sum(a,'disconnects')/n)];
}));
function show(c){
 const here=r=>r.control===c&&r.sample===$('year').value;
 const a=data.phases.filter(here),m=Math.max(...a.map(r=>+r.p99))*1.03;
 const pos=x=>100*x/m+'%';
 $('phase').innerHTML='<h2>'+count(sum(a,'n'))+' timed moves · seconds per move</h2><p class="sub">The shaded band spans the middle 80%. The green line marks the median. The orange dot marks the slowest 1% threshold. All three bars share the same scale.</p>'+a.map(r=>'<div class="trace"><b>'+r.phase+'</b><div class="track"><span style="left:'+pos(r.p10)+';width:'+pos(r.p90-r.p10)+'"></span><i style="left:'+pos(r.p50)+'"></i><em style="left:'+pos(r.p99)+'"></em></div><b>'+num(r.p99,2)+' s</b></div>').join('')+tab(['Phase','Moves','Median','Mean','Std. dev.','90th','99th'],a.map(r=>[r.phase,count(r.n),...['p50','mean','sd','p90','p99'].map(k=>num(r[k],2))]));
 const b=data.choice.filter(r=>here(r)&&r.phase==='Middlegame'),mx=Math.max(...b.map(r=>+r.mean));
 $('choice').innerHTML=tab(['Uncertainty','Moves','Median','Mean','Mean time','90th'],b.map(r=>[r.choice,count(r.n),num(r.p50,2),num(r.mean,2),bar(r.mean,mx,'blue'),num(r.p90,2)]));
 const v=data.matched.find(r=>r.group===c&&r.phase==='Middlegame');
 $('match').innerHTML='<b>Comparing similar positions in '+tc(c)+'</b> &nbsp; Players took '+num(v.high_s,2)+' seconds on average with high uncertainty and '+num(v.low_s,2)+' with low uncertainty. That is '+num(v.ratio,2)+'× as long across '+v.strata+' matched groups.';
}
picker('tc',controls,'60+1',show);$('year').onchange=()=>show($('tc').value);
picker('speed',controls,'60+1',c=>{
 $('trace').innerHTML=plotTime(c,false);
 const a=data.pace.filter(r=>r.control===c&&r.model==='v3');
 $('speeds').innerHTML='<h2>Chance that this player flagged · '+tc(c)+'</h2>'+tab(['Start','Flags','Players','Rate','0 – 100%','95% interval'],a.map(r=>{
 const n=+r.human_sides,p=+r.human,k=1.96**2;
 if(!n)return [r.speed,0,0,'—','—','—'];
 const mid=(p+k/(2*n))/(1+k/n),d=1.96*Math.sqrt(p*(1-p)/n+k/(4*n*n))/(1+k/n);
 return [r.speed.replace('-',' '),r.human_flags,n,pct(p),'<div class="track"><span style="left:'+100*(mid-d)+'%;width:'+200*d+'%"></span><i style="left:'+100*p+'%"></i></div>',pct(Math.max(0,mid-d))+' – '+pct(mid+d)];
 }));
});
finish('Human clocks');
</script>
