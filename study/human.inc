<article>
<div class="cap">01 &nbsp; / &nbsp; Human play</div>
<h1>Where does the time go?</h1>
<p class="lead">A player who uses one second per move can still lose on time. The long pauses, the increment and the point at which they start to hurry all matter.</p>
<h2>How often a game ends on the clock</h2>
<div class="tiles" id="pools"></div>
<p id="audit"></p>
<div id="flags"></div>
<p class="sub">The bars show games ending in a flag. Intervals use the Wilson method. The last column counts games where a player finished a move with five seconds or less before the increment. These events can overlap.</p>
<div class="note" id="sample"></div>
<p class="sub">Each control has a sample quota. These percentages describe the games studied. They do not estimate the mix of games on Lichess. A small sample, particularly 5+2, has a wide uncertainty interval.</p>
</article>
<article>
<div class="cap">02 &nbsp; / &nbsp; Position and pace</div>
<h1>When players stop to think</h1>
<p class="lead">The typical move takes less time than the average suggests. A handful of long thinks pulls the mean upward.</p>
<div class="row"><h2>Seconds per completed move</h2><select aria-label="Time control for moves" id="speed"></select></div>
<div id="turns"></div>
<p class="sub">P90 is the time that nine moves out of ten fit within. SD measures how widely move times vary. Clock readings are rounded to seconds. A zero can be a quick reply or a premove.</p>
<h2>Do more plausible choices mean a longer think?</h2>
<p>We used Maia’s probabilities before each move. If one reply stands out, uncertainty is low. If several replies compete for attention, it is high. This measures how predictable a human choice looks to Maia. It cannot tell us whether there is a winning tactic.</p>
<div class="legend"><span><i></i>Low uncertainty</span><span><i style="background:var(--blue)"></i>High uncertainty</span><span>Mean seconds per move</span></div>
<div id="compare" class="plot"></div>
<div class="note" id="context"></div>
<p class="sub">Within each phase we match time control, move range, clock band and 400-point rating range. Each matched group gets the size of its smaller side as weight. Forced moves are excluded from this comparison. Remaining differences may reflect other features of the position.</p>
<p class="sub">Opening covers moves 2–10. After that, each queen counts four, rook two and minor piece one. Eight or fewer combined units marks the endgame. Everything else is middlegame.</p>
</article>
<article>
<div class="cap">03 &nbsp; / &nbsp; Playing speed</div>
<h1>Two players, two very different clocks</h1>
<div class="row"><b>Time left after each move, seconds</b><select aria-label="Time control for clocks" id="control"></select></div>
<div class="legend"><span><i></i>Median</span><span><i style="background:var(--ice)"></i>Middle 80% of players</span></div>
<div class="scroll" id="fan"></div>
<p id="spread"></p>
<div id="corr"></div>
<p class="sub">Correlation compares time spent on moves 2–16 with moves 17–26 for the same player in the same game. A value near zero means little linear relationship. Only games reaching move 26 contribute. Clock pressure can force someone who started slowly to speed up.</p>
<h2>What earlier studies taught us</h2>
<p><a href="https://pmc.ncbi.nlm.nih.gov/articles/PMC2965049/">Sigman and colleagues</a> found long tails in chess response times and variation over the course of a game. That motivated reporting the upper percentiles separately for each phase.</p>
<p><a href="https://github.com/CSSLab/maia3">Maia-3</a> models the choice of move by rating. We use its spread over legal moves as a measure of uncertainty, then check against human clocks. No engine search is required to calculate that spread.</p>
<p class="sub">Source · <a href="https://database.lichess.org/">Lichess open database, CC0</a>. We took a fixed 16 MiB prefix of each monthly archive and excluded repeated players, BOT accounts, tournaments, custom starts and unusable clock records. These short windows can overrepresent certain hours and regions.</p>
</article>
<script>
const games=data['human-games'], total=key=>data.counts.reduce((n,g)=>n+Number(g[key]),0);
const match=g=>games.find(r=>r.group===g);
const sum=k=>pools.reduce((a,g)=>a+Number(match(g)[k]),0);
$('pools').innerHTML=pools.map(g=>tile(g,pct(match(g).flag_rate),match(g).flags+' of '+match(g).games+' games')).join('');
$('audit').textContent='We checked every time forfeit in '+count(sum('games'))+' detailed games against the public Lichess result. '+sum('flags')+' were clock expiries. We counted the '+sum('disconnects')+' other timeouts separately.';
$('flags').innerHTML=tab(['Control','Games','Flag rate','% of games','95% interval','Reached ≤5s'],controls.map(g=>{let a=match(g);return [tc(g),a.games,bar(a.flag_rate),pct(a.flag_rate),pct(a.ci_lo)+' – '+pct(a.ci_hi),pct(a.low/a.games)]}));
$('sample').textContent='The wider clock study covers '+count(total('games'))+' games from '+count(2*total('games'))+' distinct accounts and '+count(total('turns'))+' timed moves. The detailed games also include position features. We exclude the free first move on each side.';
picker('speed',pools.concat(controls),'Blitz',g=>{
 const rows=data['human-turns'].filter(r=>r.group===g&&r.level==='All');
 $('turns').innerHTML=tab(['Phase','Moves','Median','Mean','SD','P90','P99'],phases.map(p=>{const r=rows.find(a=>a.phase===p);return [p,count(r.turns),...['median','mean','sd','p90','p99'].map(k=>num(r[k]))]}));
 const m=data['human-matched'].filter(r=>r.group===g), max=Math.max(...m.map(r=>Math.max(+r.low_s,+r.high_s)));
 $('compare').innerHTML=phases.map(p=>{const r=m.find(a=>a.phase===p);return r?line(p,r.low_s,r.high_s,max):'<small>'+p+' · No comparable groups</small>'}).join('');
 let mid=m.find(r=>r.phase==='Middlegame');
 $('context').textContent=mid&&mid.ratio?tc(g)+' middlegames · High-uncertainty moves took '+num(mid.ratio,2)+' times as long as low-uncertainty moves across '+mid.strata+' comparable groups.':'Too few matches for a middlegame comparison.';
});
picker('control',controls,'60+1',g=>{
const rows=data['human-clocks'].filter(r=>r.group===g).sort((a,b)=>a.move-b.move);
const max=Math.ceil(Math.max(...rows.map(r=>+r.p90))/4)*4;
const y=v=>201-v*170/max,x=r=>66+(r.move-5)*20;
const pts=(k,rs=rows)=>rs.map(r=>x(r)+','+y(r[k])).join(' ');
$('fan').innerHTML='<svg viewBox="0 0 750 242" role="img" aria-label="Time remaining at moves 5 to 36"><g font-family="sans-serif" font-size="14" fill="#486068">'+[0,.25,.5,.75,1].map(q=>'<path d="M54 '+y(q*max)+'H710" stroke="#d3dcda"/><text x="45" y="'+(y(q*max)+5)+'" text-anchor="end">'+q*max+'</text>').join('')+'<polygon points="'+pts('p90')+' '+pts('p10',rows.slice().reverse())+'" fill="#c2e8dc"/><polyline points="'+pts('median')+'" fill="none" stroke="#007760" stroke-width="3"/>'+rows.map(r=>'<circle cx="'+x(r)+'" cy="'+y(r.median)+'" r="4" fill="#007760"/><text text-anchor="middle" x="'+x(r)+'" y="'+(y(r.median)-10)+'">'+num(r.median,0)+'s</text><text x="'+x(r)+'" y="226" text-anchor="middle">'+r.move+'</text>').join('')+'</g></svg>';
let r=rows.find(v=>v.move==='16'),s=data['human-speed'].find(r=>r.group===g);
$('spread').textContent='At move 16, the middle 80% of '+count(r.sides)+' players had '+num(r.p10)+' to '+num(r.p90)+' seconds left. Each checkpoint includes only games that reached it.';
$('corr').innerHTML=tab(['Control','Players reaching move 26','Early vs later correlation'],[[tc(g),s?count(s.sides):'—',s?num(s.correlation,2):'—']]);
});
finish('Human play')
</script>
