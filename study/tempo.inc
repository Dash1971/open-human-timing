<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Tempo v1 · How long would a human think?</title>
<style>
body{margin:0;background:#f7f6f2}
#tempo{--navy:#203b50;--teal:#087368;--warm:#a34b24;--rule:#d5dedb;max-width:940px;margin:auto;padding:26px 22px;color:var(--navy);font:17px/1.58 -apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif;font-variant-numeric:tabular-nums}
#tempo *{box-sizing:border-box}
#tempo article{padding:44px 52px;margin:0 auto 24px;background:#fff;border:1px solid var(--rule);border-radius:20px}
#tempo .cap,#tempo footer{display:flex;justify-content:space-between;align-items:center;gap:8px;font-size:12px;letter-spacing:.11em;text-transform:uppercase;font-weight:700;color:#41616e}
#tempo .cap{color:var(--teal);padding-bottom:17px;border-bottom:1px solid var(--rule)}
#tempo footer{margin-top:33px;border-top:1px solid var(--rule);padding-top:15px;letter-spacing:.04em;font-size:11px}
#tempo h1,#tempo h2{font:normal clamp(42px,6vw,68px)/1.04 Georgia,serif;letter-spacing:-.04em;margin:28px 0 20px}
#tempo h2{font-size:clamp(36px,5vw,52px)}
#tempo h3{font:650 19px/1.32 -apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif;margin:0 0 6px;letter-spacing:-.015em}
#tempo em,#tempo a{color:var(--teal)}
#tempo a{text-underline-offset:4px}
#tempo p{margin:12px 0 0}
#tempo .lead{font-size:20px;line-height:1.48}
#tempo .detail,#tempo figcaption{font-size:14px;line-height:1.5;color:#4d646e}
#tempo figure{margin:26px 0 20px;padding:24px 26px;background:#f3f6f5;border-radius:14px}
#tempo figure.dark{background:#17394b;color:#f9f8f3}
#tempo .dark figcaption{color:#c5d9df}
#tempo svg{width:100%;height:auto;display:block}
#tempo .key{font-size:14px;display:flex;gap:20px;flex-wrap:wrap;margin:12px 0 5px}
#tempo .key b:before{content:"";display:inline-block;vertical-align:middle;width:22px;border-top:3px solid #f7c184;margin-right:7px}
#tempo .key b+b:before{border-top:3px dashed #69decb}
#tempo .line{display:flex;align-items:center;justify-content:space-between;gap:10px;flex-wrap:wrap}
#tempo select{font:inherit;font-size:15px;padding:7px 12px;border:1px solid #92aaa7;border-radius:7px;color:var(--navy);background:white}
#tempo .call{padding:15px 20px;border-left:3px solid var(--teal);margin-top:22px;background:#ecf5f1}
#tempo .steps{list-style:none;padding:0;margin:20px 0}
#tempo .steps li{padding:13px 0 13px 54px;position:relative;border-bottom:1px solid var(--rule)}
#tempo .steps span{position:absolute;left:0;top:15px;display:grid;place-items:center;width:36px;height:36px;border-radius:50%;color:var(--teal);background:#e5f2ed;font-size:17px;font-weight:650}
#tempo .bar{display:grid;grid-template-columns:166px 1fr 65px;align-items:center;margin:11px 0;gap:11px;font-size:15px}
#tempo .bar small{font-size:inherit}
#tempo .bar i{height:12px;display:block;border-radius:1px 6px 6px 1px;background:#497293}
#tempo .bar b{text-align:right}
#tempo .bar.ours{font-weight:700;color:var(--teal)}
#tempo .ours i{background:var(--teal)}
#tempo .ref i{background:#b75d32}
#tempo .previous i{background:#8195a0}
#tempo .duo{display:grid;grid-template-columns:1fr 1fr;gap:32px}
#tempo .duo p{font-size:16px;margin:0}
#tempo .duo strong{display:block;font:normal 38px Georgia,serif;color:var(--teal);margin-bottom:6px}
#tempo .plot{border-top:1px solid #cfdbda;margin:18px 0 0;padding-top:16px}
#tempo .plot h3{font-size:16px}
#tempo .dotrow{display:grid;grid-template-columns:40px 1fr 62px 62px;align-items:center;gap:10px;font-size:15px;margin:12px 0}
#tempo .dotrow b{text-align:right}
#tempo .dotrow b:nth-last-child(2){color:#96451b}
#tempo .dotrow b:last-child{color:var(--teal)}
#tempo .rail{height:2px;background:#c9d4d5;position:relative}
#tempo .rail i{display:block;position:absolute;height:4px;top:-1px;background:#758b96}
#tempo .rail i:after,#tempo .rail i:before{content:"";position:absolute;border-radius:50%;width:13px;height:13px;top:-5px;left:-6px;background:var(--teal)}
#tempo .rail i:after{left:auto;right:-6px;background:#b75d32}
#tempo .read{font-size:15px;display:flex;flex-wrap:wrap;gap:10px 20px;margin-top:22px}
@media(max-width:680px){
#tempo{padding:12px 0;font-size:16px}
#tempo article{padding:23px 18px;border-radius:0;border-width:1px 0}
#tempo .lead{font-size:18px}
#tempo .cap,#tempo footer{font-size:10px}
#tempo figure{padding:18px 14px;margin:20px -6px}
#tempo .bar small{display:none}
#tempo svg{font-size:21px}
#tempo .bar{grid-template-columns:100px 1fr 49px;gap:7px;font-size:13px}
#tempo .dotrow{grid-template-columns:34px 1fr 52px 52px;font-size:13px;gap:7px}
#tempo .steps li{padding-left:41px}
#tempo .steps span{width:29px;height:29px}
#tempo .duo{gap:14px}
#tempo .duo p{font-size:14px}
#tempo .duo strong{font-size:29px}
#tempo .key{font-size:13px}
}
@page{size:900px 1130px;margin:0}
@media print{
body{background:white;print-color-adjust:exact;-webkit-print-color-adjust:exact}
#tempo{padding:0;max-width:none}
#tempo article{break-after:page;margin:0;border:0;border-radius:0;position:relative;height:1129px;padding:53px 62px}
#tempo article:last-child{break-after:auto}
#tempo h1{font-size:64px;margin:20px 0 15px}
#tempo figure.dark{padding:18px 30px;margin:18px 0 12px}
#tempo figure.dark svg{max-height:298px}
#tempo footer{position:absolute;bottom:43px;left:62px;right:62px}
#tempo select{appearance:none;border:0;padding:0;background:transparent;font-weight:600}
#tempo .dark select{color:white}
#tempo .online{display:none}
}
</style></head><body>
<main id="tempo">
<article>
<div class="cap"><span>Open Human Timing · Tempo v1</span><span>01 / Goal</span></div>
<h1>How long would<br><em>a human think?</em></h1>
<p class="lead">A familiar opening move takes a moment. A quiet position with three tempting replies can eat up half your clock. Can we predict how long people think without training and running another large neural network?</p>
<figure class="dark">
<div class="line"><h3>Seconds per move</h3><select id="pace" aria-label="Time control for the pace chart">@@CLOCKS@@</select></div>
<div class="key"><b>Lichess players</b><b>Tempo v1</b></div>
<div id="curve">@@CURVE@@</div>
<figcaption>Median seconds per move, grouped by move number. Later points include only games that lasted that long. The dashed line shows Tempo replaying the recorded moves with its own clocks.</figcaption>
</figure>
<p>In 1+1 Bullet (a minute plus one second per move), people took a median of <b>0.92 seconds</b> on moves 2–5. That climbed to <b>2.36 seconds</b> on moves 16–20, then fell to <b>1.11 seconds</b> by moves 46–50. Tempo tracks the rise and stays a little slower at the end.</p>
<p class="call"><b>Tempo v1</b> estimates a range of thinking times for each position and samples from it. We’re aiming to include it in <b>Mobile Maia 2.9</b>.</p>
<footer><span>Mobile Maia · Research</span><span>December 2026 · 01 / 04</span></footer>
</article>
<article>
<div class="cap"><span>Tempo v1</span><span>02 / Approach</span></div>
<h2>Let the position set the pace.</h2>
<p class="lead">We studied 213,377 timed moves from 3,360 Lichess games across eleven time controls. One clue was already in Maia’s move predictions.</p>
<figure>
<h3>When several moves look plausible, people pause</h3>
<div class="detail">Mean thinking time in 1+1 middlegames, grouped by how widely Maia spreads its move probabilities.</div>
@@CHOICES@@
<figcaption>Across 3,429 decisions, the high-uncertainty group took 81% longer on average. A single tempting move can hide a tactical trap.</figcaption>
</figure>
<ol class="steps">
<li><span>1</span><h3>Read the position and clock</h3>Use the probabilities Maia already calculated, the number of legal moves, material, move number, time control and time left.</li>
<li><span>2</span><h3>Give each player a pace</h3>Choose very fast, fast, normal, slow or very slow. Vary the pace a little each game and again every five turns, so a fast player can still stop to think.</li>
<li><span>3</span><h3>Sample a time and let the clock run</h3>Look up a distribution fitted to human games and draw a target. Subtract the time already spent computing the move. If the clock runs out first, the player can lose on time.</li>
</ol>
<div class="duo"><p><strong>86 KB</strong>The fitted table works offline in Dart, JavaScript and Python.</p><p><strong>1.21 µs</strong>Median Dart timing calculation on a desktop with inputs ready. This excludes Maia inference and phone overhead.</p></div>
<footer><span>Open Human Timing</span><span>02 / 04</span></footer>
</article>
<article>
<div class="cap"><span>Tempo v1</span><span>03 / Results</span></div>
<h2>Two ways to judge the clock.</h2>
<p class="lead">Tempo came closest to the average time people spent. Maia Ponder was better at predicting how much time a player might take in a particular position.</p>
<figure>
<div class="line"><h3>Same positions, same clock readings</h3><select id="sample" aria-label="Choose a group for the comparison">@@GROUPS@@</select></div>
<div id="results" aria-live="polite">@@RESULTS@@</div>
<figcaption>Forecast error uses the continuous ranked probability score (CRPS). It rewards a model for putting probability near the time the human actually took. Zero is a perfect forecast.</figcaption>
</figure>
<p>Across the full sample, Tempo averaged <b>2.2% longer</b> than people. It cut forecast error by <b>37% against Mute Chess</b> and <b>38% against Mobile Maia</b>. Ponder’s error was about 9% lower than Tempo’s.</p>
<p class="detail">Each method saw the same test positions. We used raw time targets before any extra clock protection. Mute Chess and Mobile Maia used random delays that varied by time control. Mute also varied by bot personality. Maia Ponder is the standalone 23M model. This October 2026 comparison uses rounded game clocks and excludes device delays.</p>
<footer><span>Open Human Timing</span><span>03 / 04</span></footer>
</article>
<article>
<div class="cap"><span>Tempo v1</span><span>04 / Future work</span></div>
<h2>The last few seconds.</h2>
<p class="lead">Matching average thinking time still leaves a gap in Bullet. Human players ran out of time more often than Tempo did on the same game lines.</p>
<figure>
<h3>How often did either player run out of time?</h3>
<p class="detail">Share of games ending on the clock, including draws. The dots share a 0–60% scale.</p>
<div class="dotrow"><span></span><span></span><b>Human</b><b>Tempo</b></div>
@@FLAGS@@
<figcaption>296 Bullet games from a separate 2024 evaluation. Each recorded game was replayed 100 times across all 25 speed pairings. Simulations stop at the end of the recorded game, even if both clocks still have time.</figcaption>
</figure>
<ol class="steps">
<li><span>1</span><h3>Follow the path into time trouble</h3>In 1+1, Tempo reaches the last five seconds less often than people. Once there it can already be too slow. We want to find out where it saves time earlier in the game.</li>
<li><span>2</span><h3>Recognise hidden difficulty</h3>Compare forced replies, familiar openings and deceptive tactics. Check whether recent moves help predict long pauses when Maia strongly favours one move.</li>
<li><span>3</span><h3>Measure real play on phones</h3>Test response times, battery use and flag rates on different devices. In live games, a different reply can change how long the game lasts.</li>
</ol>
<nav class="read" aria-label="Tempo research materials"><a href="@@URL@@/study/tempo/METHODS.md">Methods &amp; replication</a><a href="@@URL@@/study/tempo/comparison.csv">Comparison data</a><a href="@@URL@@/study/tempo/PORTS.md">Use Tempo</a><a href="@@URL@@/study/clocks.pdf">Human clock study</a><a class="online" href="@@URL@@/study/tempo.pdf">Report PDF</a></nav>
<footer><span>Open Human Timing</span><span>04 / 04</span></footer>
</article>
</main>
<script>
(() => {
 const views=@@VIEWS@@;
 for (const [id,output] of [['pace','curve'],['sample','results']]) {
   const selector=document.getElementById(id);
   const draw=()=>{document.getElementById(output).innerHTML=views[id][selector.value];};
   selector.addEventListener('change',draw);
   draw();
 }
})();
</script>
</body></html>
