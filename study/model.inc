<article>
<div class="cap">01 &nbsp; / &nbsp; Model evaluation</div>
<h1>A clock for human-like chess</h1>
<p class="lead">Open Human Timing samples a delay from human games. It reuses the probabilities Maia already calculated and adds no neural network pass.</p>
<div class="tiles" id="score"></div>
<h2>Five tests on unseen games</h2>
<p id="sample"></p>
<div class="legend"><span><i></i>Earlier research model</span><span><i style="background:var(--blue)"></i>New model</span><span>Lower error is better</span></div>
<div class="plot" id="errors"></div>
<p class="sub">Errors × 100. Move times and their standard deviations use a per-move budget. Remaining clocks use the full budget. The final two compare rates in percentage points.</p>
<div id="summary"></div>
<div class="note" id="ablation"></div>
<p class="sub">Earlier means Enhanced Lookup with the opening clock adjustment. Clock only omits position features. Guarded keeps a 100 ms reserve. All are offline tests.</p>
</article>
<article>
<div class="cap">02 &nbsp; / &nbsp; Where it fits</div>
<h1>One control at a time</h1>
<div class="row"><b>Human and simulated clocks</b><select aria-label="Select control" id="control"></select></div>
<div class="legend"><span><i></i>Human</span><span><i style="background:var(--blue)"></i>New model</span><span>Seconds left after each move</span></div>
<div id="clockchart" class="plot"></div>
<p class="sub" id="clockread"></p>
<h2>Differences between personalities</h2>
<div id="styles"></div>
<p class="sub">Average seconds left at move 16. Each style plays against all five opponent styles with the same move sequences. A label describes a setting, not the identity of a human player.</p>
<h2>Typical moves and long pauses</h2>
<div id="turns"></div>
<p class="sub">Each cell shows human / model seconds. These are one-turn predictions at the human clock. P90 marks the start of the slowest tenth of moves. The phase breakdown excludes unplayed moves and clocks rounded to zero before the turn.</p>
<h2>Does the model recognize difficult choices?</h2>
<div id="hard"></div>
<p class="sub">Mean middlegame seconds at low and high Maia uncertainty, excluding forced replies. The groups can differ in remaining time and rating. Small samples can be noisy.</p>
</article>
<article>
<div class="cap">03 &nbsp; / &nbsp; Independent clock check</div>
<h1>How wide is the range of speeds?</h1>
<p class="lead">Imagine lining players up by the time they have left after move 16. Do the five bot personalities together cover as much ground as real players?</p>
<h2>Spread of clocks relative to a second human sample</h2>
<p class="sub">Each dot compares standard deviations. At 100% the spreads match. Left of the line, bots are more alike than humans. Right of it, their clocks are more varied.</p>
<div class="scroll" id="sdplot"></div>
<div class="row"><h2>Seconds left at move 16</h2><select id="speedcheck" aria-label="Time control for speed comparison"></select></div>
<div id="spreadtable"></div>
<p class="sub">P10 and P90 contain the middle 80% of clocks between them. The first row uses additional human games. The next two compare the original players with the simulations on their moves.</p>
<div class="note" id="speednote"></div>
<p class="sub" id="speedsample"></p>
</article>
<article>
<div class="cap">04 &nbsp; / &nbsp; Pressure and tradeoffs</div>
<h1>What happens near zero?</h1>
<p class="lead">Timing mistakes accumulate. We replayed each recorded line from the starting clock and let the bots spend their own time.</p>
<h2>Percentage of games ending in a flag</h2>
<div id="risk"></div>
<p class="sub">Human flags come from the Lichess result. The unguarded model can sample a delay longer than the remaining time. The guarded version limits additional waiting to keep a 100 ms reserve. A slow inference can still consume the clock.</p>
<div class="note warn" id="warning"></div>
<h2>Device speed changes the result</h2>
<div id="latency"></div>
<p class="sub">Clock tests assume a fixed processing cost per move plus 50 ms for submission. The latency tests change processing time only. They do not measure network or device jitter.</p>
<p>The human line ends at its recorded endpoint. A confirmed clock loss adds one final unplayed decision. A simulation cannot tell us how someone would change moves, resign or play on if they had different time left.</p>
</article>
<article>
<div class="cap">05 &nbsp; / &nbsp; Inside the sampler</div>
<h1>From probabilities to a pause</h1>
<h2>1 &nbsp; Find the clock distribution</h2>
<p>Read the starting time, increment, move number and time left. For the first 16 moves subtract earned increments to measure time genuinely spent. The fitted table gives quick replies, ordinary moves and occasional long pauses different chances.</p>
<h2>2 &nbsp; Adjust for the person and the position</h2>
<p>Draw one random number for timing. The speed setting nudges it toward shorter or longer waits, more strongly in the opening. The position correction learns how far up the timing distribution human moves fall, based on game phase and how many plausible choices Maia sees. A forced reply has its own category.</p>
<h2>3 &nbsp; Count time already used</h2>
<p>Subtract inference and submission from the total target. A caller can reserve time for safe submission and must still obey its own game deadline. Timing never changes the selected chess move.</p>
<div class="tiles"><div>Python<strong>5.93 µs</strong><small>CPU per call</small></div><div>Node<strong>0.35 µs</strong><small>CPU per call</small></div><div>Dart<strong>1.61 µs</strong><small>Elapsed per call</small></div></div>
<p class="sub">Arm64 Mac, warm median of five batches of 30,000 samples including the wait calculation. Table loading, Maia inference, calculating entropy and actual sleeps are excluded. No phone measurements. All three ports agreed to within 10⁻⁸ seconds on 600 cases.</p>
<h2>Other approaches worth studying</h2>
<p><a href="https://blog.ml.cmu.edu/2025/04/21/allie-a-human-aligned-chess-bot/">ALLIE</a> learns thinking time alongside move and outcome prediction. <a href="https://arxiv.org/abs/2606.04473">ChessMimic</a> separates those jobs into specialized models. Our <a href="https://github.com/Dash1971/open-human-timing/blob/codex/clock-ceiling-experiment/REPORT.md">earlier study of Maia Ponder</a> motivated testing whether a small lookup can reuse information from the existing policy. These projects use different tasks and samples. Their published scores are not directly comparable.</p>
<p><a href="https://github.com/Dash1971/open-human-timing/blob/codex/clock-ceiling-experiment/study/README.md">Reproduce the experiment and download the data ↗</a></p>
</article>
<script>
const sum=data['test-summary'],get=(mode,pool='Equal')=>sum.find(x=>x.mode===mode&&x.pool===pool);
const model=get('model'),early=get('earlier');
const controlsData=data['test-controls'],lookup=(m,c)=>controlsData.find(r=>r.mode===m&&r.control===c);
const available=controls.filter(c=>lookup('model',c)),n=available.reduce((n,c)=>n+Number(lookup('model',c).games),0);
const improvement=1-model.score/early.score;
$('score').innerHTML=tile('Combined error',pct(Math.abs(improvement)),improvement>=0?'lower than earlier':'higher than earlier')+tile('Held-out games',count(n),'May & June')+tile('Timing table','73 KB','Shared by three ports');
$('sample').textContent='January to March supplied training data. April selected one of 54 settings. We froze the model before testing it on '+count(n)+' games from different players. Each pool and each of the five tests has equal weight.';
const names=['Time per move','Move-time SD','Clock distance','Time trouble','Flags'],keys=['turn_w1','turn_sd_error','clock_w1','low_error','flag_error'];
const max=Math.max(...keys.flatMap(k=>[model[k]*100,early[k]*100]));
$('errors').innerHTML=keys.map((k,i)=>line(names[i],early[k]*100,model[k]*100,max)).join('');
$('summary').innerHTML=tab(['Combined error × 100','Earlier','Clock only','New model','Guarded'],[...pools,'Equal'].map(p=>[p==='Equal'?'All pools':p,...['earlier','clock','model','reserve'].map(m=>num(get(m,p).score*100,2))]));
$('ablation').textContent='The new model tracks move times and their variation more closely in the combined results. It misses time trouble and flag rates by more. In Bullet, the flag-rate error rose from '+num(100*get('earlier','Bullet').flag_error)+' to '+num(100*get('model','Bullet').flag_error)+' percentage points.';
const more=data['speed-check'],extra=available.map(c=>more.find(r=>r.control===c)).filter(Boolean);
const X=v=>90+(v-70)*10;
$('sdplot').innerHTML='<svg viewBox="0 0 750 367" role="img" aria-label="Simulated clock spread as a percentage of human spread">'+[70,80,90,100,110,120,130].map(k=>'<path d="M'+X(k)+' 35v326" stroke="'+(k===100?'#142f38':'#ccd7d6')+'"/><text x="'+X(k)+'" y="22" text-anchor="middle" font-size="14">'+k+'%</text>').join('')+extra.map((r,i)=>{const y=54+32*i,v=100*r.bot_sd/r.other_sd,x=X(v);return '<text x="4" y="'+(y+5)+'">'+tc(r.control)+'</text><path d="M390 '+y+'H'+x+'" stroke="#94b5dd" stroke-width="6"/><circle cx="'+x+'" cy="'+y+'" r="6" fill="#315baf"/><text x="'+(x+(v>=100?13:-13))+'" y="'+(y+5)+'" text-anchor="'+(v>=100?'start':'end')+'" fill="#264884">'+num(v,0)+'%</text>'}).join('')+'</svg>';
picker('speedcheck',extra.map(r=>r.control),'60+1',c=>{
 const r=extra.find(r=>r.control===c);
 $('spreadtable').innerHTML=tab(['Sample','P10','Median','P90','SD'],['other','human','bot'].map((src,i)=>[['Other players','Original players','Model'][i],...['p10','p50','p90','sd'].map(k=>num(r[src+'_'+k]))]));
 $('speednote').textContent='In '+tc(c)+', the middle 80% of '+r.additional_sides+' other players had '+num(r.other_p10)+' to '+num(r.other_p90)+' seconds left. The same range for simulated players was '+num(r.bot_p10)+' to '+num(r.bot_p90)+' seconds.';
});
$('speedsample').textContent='Supplementary check after model selection. '+count(extra.reduce((n,r)=>n+Number(r.additional_sides)/2,0))+' other May and June games reached move 16. There were no extra 5+2 games. The five styles have equal weight by design. We cannot infer a player’s lifelong habits from one game.';
const pair=(a,b)=>'<b>'+num(a)+'</b> / <span class="blue">'+num(b)+'</span>';
picker('control',available,'60+1',c=>{
const clocks=data['test-clocks'].filter(x=>x.mode==='model'&&x.control===c);
let mx=Math.max(...clocks.flatMap(x=>[+x.human_mean,+x.bot_mean]));
$('clockchart').innerHTML=clocks.map(r=>line('Move '+r.move,r.human_mean,r.bot_mean,mx)).join('');
let a=clocks.find(x=>x.move==='16');
$('clockread').textContent=a?'At move 16, '+a.sides+' human clocks had a standard deviation of '+num(a.human_sd)+' seconds. The model’s was '+num(a.bot_sd)+' seconds. Later checkpoints use only games that reached them.':'No games reached move 16.';
$('styles').innerHTML=a?tab(['Very Fast','Fast','Normal','Slow','Very Slow'],[['very-fast','fast','normal','slow','very-slow'].map(k=>num(a[k])+'s')]):'—';
const t=data['test-turns'].filter(x=>x.mode==='model'&&x.control===c);
$('turns').innerHTML=tab(['Phase','Turns','Mean','SD','P90'],t.filter(x=>x.ambiguity==='All').map(r=>[r.phase,r.n,...['mean','sd','p90'].map(k=>pair(r['human_'+k],r['bot_'+k]))]));
$('hard').innerHTML=tab(['Uncertainty','Turns','Human','Earlier','New model'],t.filter(r=>r.phase==='Middlegame'&&['Low','High'].includes(r.ambiguity)).map(r=>[r.ambiguity,r.n,num(r.human_mean),num(data['test-turns'].find(x=>x.mode==='earlier'&&x.ambiguity===r.ambiguity&&x.phase===r.phase&&x.control===c).bot_mean),num(r.bot_mean)]));
});
$('risk').innerHTML=tab(['Control','Games','Human','Earlier','New model','Guarded'],available.map(c=>{const r=lookup('model',c);return [tc(c),r.games,pct(r.human_flag),pct(lookup('earlier',c).bot_flag),pct(r.bot_flag),pct(lookup('reserve',c).bot_flag)]}));
const gap=data['flag-check'].find(r=>r.control==='60+1');
$('warning').textContent='1+1 stands out. The model flagged '+num(-100*gap.model_minus_human)+' percentage points less often than humans. Resampling the 40 games gives a rough 95% range of '+num(-100*gap.hi)+' to '+num(-100*gap.lo)+' points less. The five 5+2 games are too few for a reliable estimate.';
$('latency').innerHTML=tab(['Processing','Flag error (pp)','Low-clock error (pp)','Combined × 100'],['model','500ms','1000ms'].map((m,i)=>[['95 ms','500 ms','1,000 ms'][i],num(100*get(m).flag_error),num(100*get(m).low_error),num(100*get(m).score,2)]));
finish('The model')
</script>
