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
<div class="cap">01 &nbsp; / &nbsp; Tempo v3 &nbsp; · &nbsp; Independent evaluation</div>
<h1>Teaching a bot to spend time</h1>
<p class="lead">A fast player can stop for a difficult move. A slow player can reel off a familiar sequence. Giving the bot both a usual speed and a temporary rhythm brought its clocks closer to human play.</p>
<div class="tiles" id="results"></div>
<h2>Seven ways a clock can look wrong</h2>
<p class="sub"><b class="sea">Tempo v3</b> above <b class="blue">uncapped v2</b> in each pair. Shorter is better. Values are normalized errors multiplied by 100. Flag and low-clock errors are percentage points.</p>
<div class="plot" id="metrics"></div>
<h2>Does the improvement hold across speeds?</h2>
<div id="summary"></div>
<p class="sub">Combined error × 100. All seven measures get equal weight. Average controls equally inside Bullet, Blitz and Rapid, then give each pool one vote. Protected v2 tries to keep 100 ms. Pressure v2 adds time to selected late Bullet moves. Both uncapped versions allow the clock to expire.</p>
<p class="note">The combined score improved for all 11 controls. The largest gain was in how one move’s speed relates to the next. The flag-rate gap improved in six controls and widened in five.</p>
<p class="sub">1,219 training games from 2026 · 1,118 tuning games from 2025 · 1,023 held-out games from 2024. Parameters and evaluation rules were frozen before scoring the last group. The replays follow recorded chess moves and vary the clocks.</p>
</article>
<article>
<div class="cap">02 &nbsp; / &nbsp; Decisions</div>
<h1>Fast replies and long pauses</h1>
<p class="lead">The model starts with the time control, game stage and remaining clock. It then shifts the odds of a long think depending on how many moves Maia finds plausible.</p>
<div class="row"><label>Clock <select id="decision"></select></label><label>Compare <select id="which"><option value="live">Simulated clocks</option><option value="sample">Human clocks</option></select></label></div>
<h2>Move times in seconds</h2>
<div id="moves"></div>
<p class="sub">The 90th percentile is the threshold for the slowest ten moves in a hundred. Simulated clocks follow the bot until expiry. Human clocks put it at each recorded position with the original time left. Only completed moves contribute durations.</p>
<h2>Median time by move number</h2>
<div id="trace"></div>
<p class="sub"><b class="sea">Human</b> in solid green and <b class="blue">v3</b> in dashed blue, each using its own clock. Later groups contain only games still in play.</p>
<h2>Does the bot slow down for difficult choices?</h2>
<p class="sub">Mean seconds in the middlegame, using the same human clocks. <b class="sea">Human</b> above <b class="blue">v3</b>. Positions with a single legal reply are excluded here.</p>
<div id="difficulty"></div>
<p id="contrast" class="note"></p>
<p class="sub">Opening covers moves 1–10. From move 11, endgames have at most eight points of non-pawn material across both sides, counting a queen as four, a rook as two and a bishop or knight as one. Other positions are middlegames.</p>
</article>
<article>
<div class="cap">03 &nbsp; / &nbsp; Speed and variability</div>
<h1>One bot, several rhythms</h1>
<p class="lead">A personality changes the odds of playing quickly. Every five timed turns the bot draws a temporary pace. Each move also gets a fresh draw. Removing the temporary pace makes neighbouring turns too independent.</p>
<label>Clock <select id="profile"></select></label>
<h2>Time spent through move 16</h2>
<div id="spent"></div>
<p class="sub">Seconds per player after deducting increments, for games that reach this point. A smaller standard deviation means players cluster more tightly around their typical time.</p>
<h2>Who actually flags?</h2>
<div id="starters"></div>
<p class="sub">Measured starts use the same time-spent boundaries for humans and bots. The rate counts the individual player who flags. The final column instead groups bots by their assigned setting across all games, regardless of how quickly they started.</p>
<h2>How settings change the clock</h2>
<div id="personality"></div>
<p class="sub">Average seconds remaining. Each assigned style faces all five opponent styles equally. A player who runs out stays at zero in this clock diagnostic. The opponent’s hypothetical clock can keep running.</p>
</article>
<article>
<div class="cap">04 &nbsp; / &nbsp; Expiry</div>
<h1>Where the clock still falls short</h1>
<p class="lead">In 1+1, 51 of 104 human games ended on the clock. The old reserve prevented every simulated flag. Removing it recovered part of the gap. Changing the distribution of thinking time recovered more.</p>
<div class="tiles" id="bullet"></div>
<h2>Games ending by clock expiry · either player</h2>
<div id="rates"></div>
<p class="sub">The last column shows the 95% interval for the v3 rate minus the human rate, in percentage points. We resampled whole games 10,000 times, keeping the 100 replays together. Intervals are per control. A negative gap means fewer simulated flags.</p>
<p class="note warn">1+0 and 2+1 remain well below the human rate. At 5+3 the model overshoots. At 1+1, v3 reduces the absolute gap by 13.8 points versus uncapped v2, with a paired interval of 9.2 to 16.0 points. Its move distribution error rises slightly, even as its spread improves.</p>
<p class="sub">A game stops at the first missed deadline. A player receives the increment only after a successful move. When the recorded line ends before either model flags, the replay records no flag. A real game could continue.</p>
</article>
<article>
<div class="cap">05 &nbsp; / &nbsp; Stress tests</div>
<h1>Why the last seconds matter</h1>
<label>Clock <select id="risk"></select></label>
<h2>How often does a decision cost the game?</h2>
<div id="banks"></div>
<p class="sub">Counts of flags by time left at the start of a turn. The middle estimate gives v3 the human clock on every decision and adds up its risks. Several turns from a single game can contribute. The right column follows v3’s own clock and counts only the first flag.</p>
<p id="low" class="note"></p>
<h2>What if play continues?</h2>
<div id="extra"></div>
<p class="sub">Separate 2025 sensitivity check. Only lines ending in a human flag have a generated continuation. Each column permits up to that many extra full moves. These possible futures help explain the gap but cannot correct it.</p>
<h2>How much does device speed matter?</h2>
<div id="lag"></div>
<p class="sub">2024 replays. Each turn costs at least the stated processing time plus 50 ms for submission. The processing assumptions include choosing a move. A slower device can change the flag rate even if timing lookup itself is cheap.</p>
<div class="note warn">The 1+1 replay gets into severe pressure less often than humans. Deliberately adding delay only in the final seconds risks overcorrecting the players already there.</div>
</article>
<article>
<div class="cap">06 &nbsp; / &nbsp; Replication</div>
<h1>A small table and three draws</h1>
<p class="lead">The timing step reuses the probabilities from the move predictor. One 86,297-byte file drives Python, JavaScript and Dart. No extra network inference is required.</p>
<h2>What earns its place?</h2>
<p class="sub">Additional comparisons after the main evaluation, with no refitting. Lower combined error is better. The seven measures on page 1 do not score uncertainty groups separately.</p>
<div id="remove"></div>
<p class="note">Hiding Maia’s uncertainty slightly improves the combined score, but the error in mean times across low, medium and high uncertainty rises fourfold. Keep this input when the goal includes slowing down in complicated positions.</p>
<h2>How much work per move?</h2>
<div id="cost"></div>
<p class="sub">Desktop arm64, timed locally over five warm runs of 30,000 calls after one warm-up. These are lookup and delay calculations with prepared inputs. Excludes loading, probability extraction, random draws, chess inference and actual waiting. Mobile performance has yet to be measured.</p>
<h2>How to repeat the study</h2>
<p>Start with the <a href="https://github.com/Dash1971/open-human-timing/blob/codex/clock-ceiling-experiment/study/tempo/METHODS.md">replication guide</a>. The published moves, clocks and position features let you rebuild the table, reproduce the comparison and regenerate both reports offline once dependencies are installed.</p>
<p>Inspect the <a href="https://github.com/Dash1971/open-human-timing/blob/fc4b3633aced4d9220c6bdbd0fade04e48caf1cf/study/tempo/PLAN.md">frozen plan</a> and the <a href="https://github.com/Dash1971/open-human-timing/tree/codex/clock-ceiling-experiment/study/tempo/validation">per-game results</a>. The test uses all 25 ordered style pairs four times per game. A different mix of opponents or app deadlines will change the rates.</p>
</article>
<script>
@@TIMELINE@@
const subset=(k,c,m='v3')=>data[k].filter(r=>r.control===c&&r.model===m);
const avg=(m,p='Equal')=>data.summary.find(r=>r.model===m&&r.pool===p);
const imp=k=>pct(1-avg('v3')[k]/avg('v2')[k]);
$('results').innerHTML=tile('Combined error','−'+imp('score'),'vs uncapped v2')+tile('Spread error','−'+imp('spread'),'std. dev. of move times')+tile('Flag-rate gap',num(100*avg('v3').flags,2)+' pt','down from '+num(100*avg('v2').flags,2)+' points');
$('metrics').innerHTML=Object.entries({move:'Move distribution',spread:'Time spread',clock:'Time left',low:'Reached 5 sec',flags:'Game flags',pace:'Flags by pace',rhythm:'Rhythm'}).map(([k,n])=>line(n,100*avg('v3')[k],100*avg('v2')[k],18,2)).join('');
$('summary').innerHTML=tab(['Model',...pools,'Combined'],[['protected','Protected v2'],['v2','Uncapped v2'],['pressure','Pressure v2'],['v3','Tempo v3']].map(([m,n])=>[n,...[...pools,'Equal'].map(p=>num(100*avg(m,p).score,2))]));
function decision(c){
 $('trace').innerHTML=plotTime(c,true);
 const a=subset('phases',c),b=$('which').value;
 $('moves').innerHTML=tab(['Phase','Source','Median','Mean','Std. dev.','90th','99th'],a.flatMap(r=>['human',b].map(x=>[x==='human'?r.phase:'',x==='human'?'Human':'<b>Tempo</b>',...['p50','mean','sd','p90','p99'].map(k=>num(r[x+'_'+k],2))])));
 const t=subset('difficulty',c),b0=subset('difficulty',c,'no-entropy'),mx=Math.max(...t.flatMap(r=>[+r.human_mean,+r.model_mean]));
 $('difficulty').innerHTML=t.map(r=>line(r.choice+' uncertainty',r.human_mean,r.model_mean,mx,2)).join('');
 $('contrast').textContent='Without Maia’s choice information, the average time for '+tc(c)+' is '+num(b0[0].model_mean,2)+' s for low uncertainty and '+num(b0[2].model_mean,2)+' s for high uncertainty. With it, the two averages are '+num(t[0].model_mean,2)+' s and '+num(t[2].model_mean,2)+' s.';
}
picker('decision',controls,'60+1',decision);$('which').onchange=()=>decision($('decision').value);
picker('profile',controls,'60+1',c=>{
 const a=subset('styles',c),p=subset('pace',c),name=x=>x.replace('-',' ');
 $('spent').innerHTML=tab(['Source','10th','Median','90th','Std. dev.','Spread'],[['human','Human'],['v2','Uncapped v2'],['independent','Fresh draw only'],['no-block','No temporary pace'],['v3','Tempo v3']].map(([m,n])=>{
 const r=subset('speed',c,m)[0];return [n,...['p10','p50','p90','sd'].map(k=>num(r[k],2)),bar(r.sd,Math.max(...data.speed.filter(z=>z.control===c).map(z=>+z.sd)))];}));
 $('starters').innerHTML=tab(['Speed','Human flags','Human rate','v3 by start','v3 by setting'],p.map((r,i)=>[name(r.speed),r.human_flags+' / '+r.human_sides,r.human? pct(r.human):'—',r.simulated?pct(r.simulated):'—',pct(a[i].own)]));
 $('personality').innerHTML=tab(['Setting','Move 10','Move 16','Move 26','At move 26'],a.map(r=>[name(r.style),...[10,16,26].map(n=>num(r['clock'+n])),bar(r.clock26,Math.max(...a.map(v=>+v.clock26)),'blue')]));
});
const rate=(c,m)=>pct(subset('scores',c,m)[0].simulated);
$('bullet').innerHTML=tile('1+1 · Protected v2',rate('60+1','protected'),'100 ms reserve')+tile('Uncapped v2',rate('60+1','v2'),'natural expiry')+tile('Tempo v3',rate('60+1','v3'),'human rate 49.0%');
$('rates').innerHTML=tab(['Clock','Games','Humans','Protected','v2','Pressure','v3','Gap interval'],data.paired.filter(r=>r.reference==='v2').map(r=>[tc(r.control),r.games,pct(r.human),rate(r.control,'protected'),pct(r.old),rate(r.control,'pressure'),'<b>'+pct(r.new)+'</b>',num(100*r.residual_lo)+' to '+num(100*r.residual_hi)]));
picker('risk',controls,'60+1',c=>{
 const a=subset('pressure',c),r=subset('scores',c)[0];
 $('banks').innerHTML=tab(['Time left','Decisions','Human','v3 on human clocks','v3 on own clocks'],a.map((r,i)=>[['<2 s','2 to <5 s','5 to <10 s','10 to <30 s','30 s or more'][i],count(r.decisions),r.human_flags,num(r.predicted_at_human_bank,2),num(r.simulated_flags,2)]));
 $('low').textContent='In '+tc(c)+', '+pct(r.human_low)+' of human games and '+pct(r.simulated_low)+' of Tempo games reached five seconds or less after a successful move, before the increment.';
 const ext=subset('horizon',c);
 $('extra').innerHTML=tab(['Source',...ext.map(r=>'+'+r.extra_moves)],['v2','v3'].map(m=>[m+' · '+tc(c),...subset('horizon',c,m).map(r=>pct(r.simulated))]))+'<p class="sub">Human rate '+pct(ext[0].human)+' · '+ext[0].endings+' recorded clock endings.</p>';
 const lag=subset('latency',c);
 $('lag').innerHTML=tab(['Processing',...lag.map(r=>Math.round(1000*r.processing)+' ms')],[['Game flag rate',...lag.map(r=>pct(r.flags))]]);
});
$('remove').innerHTML=tab(['Timing rule','Error × 100','Combined error'],[['independent','Independent moves'],['no-block','Personality only'],['no-entropy','No Maia uncertainty'],['guarded-v3','Keep 100 ms'],['v3','Complete v3']].map(([m,n])=>{const r=subset('sensitivity','Equal',m)[0];return [n,num(100*r.score,2),bar(r.score,.1)]}));
$('cost').innerHTML=tab(['Runtime','Median per call','Clock used','Parity cases'],[['JavaScript','0.56 µs','CPU','1,608'],['Dart','1.21 µs','Elapsed','1,608'],['Python','12.05 µs','CPU','1,608']]);
finish('Tempo v3');
</script>
