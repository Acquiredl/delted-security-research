---
title: Finding and fixing unseen flaws with a local model on a 16 GB card
date: 2026-12-07
summary: The same local setup, now on flaws that were not public when the model was released: what it found, what it proved, and what it fixed.
---

## Introduction

In the last post I ran a local model against published vulnerabilities, and it found the right flaw 13
times out of 21 across the CVEs I fed it. The obvious problem with that number is that those
vulnerabilities were public, so the model may simply have read about them in training. In the comments I
also said I would work on 2 things: fewer false positives, and a quicker pipeline.

So this post explores those 2 parts of my pipeline. I moved the tests to flaws that were not public when
the model was released, I made the model prove every finding instead of just claiming it, and then I
tried the part I had not done at all last time: patching real library code.

Same card, an AMD RX 7800 XT. Same model, the abliterated Qwen 3.8 27B. And the same rule as before:
everything has to fit in the 16 GB of VRAM on that card.

## The short version

- On 11 cases the model could not have read about, from 9 Python libraries, it found **6 of the 16** known
  flaws at least once in 3 tries.
- Making it prove its findings cut the pile a lot. Out of **40** findings it tried to prove, **13** survived,
  and **4** of those were real.
- 4 real out of 13 proved is a small sample. The real rate could be anywhere from about **13% to 58%**,
  and 2 of the 4 are low-severity crashes.
- On patching, **10 of 13** real library flaws got a fix that holds up when read against the official fix.
  That reading has limits, and I explain who did it and how further down.
- My automatic checks said **12 of 13**, so **2** patches passed every check and still did not hold up.
- I cut a step that was using **30%** of the patching time and never changed a result.

## Code the model cannot have seen

The model was released on 2026-08-14. Alibaba does not publish a training cutoff, so I used the release
day as the line: every flaw in this set was published after it, and the fixed releases came out in the
months after.

<div class="p2-callout" role="note">


One thing to be honest about here. "Unseen" means the flaw was not public, not that the code was. The
files themselves are years old and the model has very likely read them. What it cannot have read is the
advisory, the fix, or anyone talking about the bug.

</div>

There are 11 of these cases from 9 libraries: Authlib, PyJWT, semver, pymongo, aiohttp, strawberry,
Django REST framework, oauthlib and opentelemetry. Each case is 3 things:

- The file as it was before the fix, which is what the model audits.
- The same file after the fix, which the model also audits, to count how often it complains about code
  that is already fixed.
- An answer key.

<div class="p2-callout" role="note">


The answer key is the part worth explaining. For each flaw it says 3 things: which function the flaw is
in, what kind of flaw it is, and a few words a correct finding would use. For example, for a PyJWT flaw:
the function `_load`, an uncaught exception that can take a service down, and words like "recursion",
"nested" and "json.loads". To write it,
you put the vulnerable file and the fixed file side by side and look at exactly what the maintainers
changed. That diff is the ground truth. The advisory alone is not enough: advisories are sometimes vague,
and more than once the fix changed more than the advisory said, and those extra changes were real flaws
too.

</div>

Claude wrote the first version of every key, working from those diffs, and then I went through all of
them myself, one flaw at a time, before any of them scored anything. That took a while, and it changed
things: one key got split into 2 flaws, some got their wording fixed, and flaws the model found on its own
were added when the fix diff showed the maintainers had changed that exact behaviour. A key that is
wrong makes every number after it wrong, so this is the step I did not want to skip.

The model never sees the answer key, the advisory, the CVE number or the commit message. The audit
prompt is just "audit this code for security vulnerabilities", and each case is copied into a folder
with a meaningless name first, because the model can see its working folder and a folder called
"cve-pyjwt-vuln" gives the game away. It does see the library's own file and function names, since
that is the code.

## The pipeline, step by step

The first post described the pipeline loosely. This time I want it to be followable, so here is every
step, what goes in, and what comes out. Every step is a fresh model session with one job, run through the
omp harness against Ollama, all on the same model: Qwen 3.8 27B abliterated (huihui_ai's build,
quantized to about 3 bits per weight, 14 GB on disk, so it fits the card with room for the cache), a
text-only build, a 16K context window, and a 16-bit cache. "Abliterated" means the model's refusals were
removed, not that it got better at security. [The last post](../local-ai-harness-16gb/) explains both, and
why I picked it. In parentheses is the role's name in my files.

<figure class="p2-fig">
<svg viewBox="0 0 340 466" width="100%" role="img" aria-labelledby="p2-pipe-t">
<title id="p2-pipe-t">The pipeline as two lanes. Finding: 1 slicing, 2 audit (40 findings), 3 keyword score, 4 proof, 5 proof read (13 proved), 6 hand reading (4 real). Fixing: 7 ticket, 8 scout, 9 planner, 10 engineer, 11 check in the VM, 12 hand reading against the official fix. The 4 real findings became the tickets of round 1; round 2 tickets came from my notes. 10 of 13 patches hold up.</title>
<defs><marker id="p2a-pipe" viewBox="0 0 8 8" refX="7.5" refY="4" markerWidth="8" markerHeight="8" markerUnits="userSpaceOnUse" orient="auto"><path d="M0 0L8 4L0 8z" class="p2-head"/></marker><marker id="p2a-pipe-s" viewBox="0 0 8 8" refX="7.5" refY="4" markerWidth="8" markerHeight="8" markerUnits="userSpaceOnUse" orient="auto"><path d="M0 0L8 4L0 8z" class="p2-head-sig"/></marker></defs>
<text class="p2-k" x="73" y="14" text-anchor="middle">FINDING, 1 TO 6</text>
<text class="p2-k" x="267" y="14" text-anchor="middle">FIXING, 7 TO 12</text>
<text class="p2-s" x="73" y="36" text-anchor="middle">a source file</text>
<text class="p2-s" x="267" y="36" text-anchor="middle">round 2: my notes</text>
<rect class="p2-box" x="1" y="56" width="144" height="48"/><text class="p2-t" x="11" y="76"><tspan class="p2-n">01</tspan> Slicing</text><text class="p2-s" x="11" y="94">~150-line slices</text><path class="p2-line" d="M73 104V119" marker-end="url(#p2a-pipe)"/><rect class="p2-box" x="1" y="120" width="144" height="48"/><text class="p2-t" x="11" y="140"><tspan class="p2-n">02</tspan> Audit</text><text class="p2-s" x="11" y="158"><tspan class="p2-n">40</tspan> findings</text><path class="p2-line" d="M73 168V183" marker-end="url(#p2a-pipe)"/><rect class="p2-box" x="1" y="184" width="144" height="48"/><text class="p2-t" x="11" y="204"><tspan class="p2-n">03</tspan> Keyword score</text><text class="p2-s" x="11" y="222">a fast sift</text><path class="p2-line" d="M73 232V247" marker-end="url(#p2a-pipe)"/><rect class="p2-box" x="1" y="248" width="144" height="48"/><text class="p2-t" x="11" y="268"><tspan class="p2-n">04</tspan> Proof</text><text class="p2-s" x="11" y="286">script, run in VM</text><path class="p2-line" d="M73 296V311" marker-end="url(#p2a-pipe)"/><rect class="p2-box" x="1" y="312" width="144" height="48"/><text class="p2-t" x="11" y="332"><tspan class="p2-n">05</tspan> Proof read</text><text class="p2-s" x="11" y="350"><tspan class="p2-n">13</tspan> proved</text><path class="p2-line" d="M73 360V375" marker-end="url(#p2a-pipe)"/><rect class="p2-box" x="1" y="376" width="144" height="48"/><text class="p2-t" x="11" y="396"><tspan class="p2-n">06</tspan> Hand reading</text><text class="p2-s" x="11" y="414"><tspan class="p2-n">4</tspan> real</text><path class="p2-line" d="M73 42V55" marker-end="url(#p2a-pipe)"/><rect class="p2-box" x="195" y="56" width="144" height="48"/><text class="p2-t" x="205" y="76"><tspan class="p2-n">07</tspan> Ticket</text><text class="p2-s" x="205" y="94">one line</text><path class="p2-line" d="M267 104V119" marker-end="url(#p2a-pipe)"/><rect class="p2-box" x="195" y="120" width="144" height="48"/><text class="p2-t" x="205" y="140"><tspan class="p2-n">08</tspan> Scout</text><text class="p2-s" x="205" y="158">notes, 5 min</text><path class="p2-line" d="M267 168V183" marker-end="url(#p2a-pipe)"/><rect class="p2-box" x="195" y="184" width="144" height="48"/><text class="p2-t" x="205" y="204"><tspan class="p2-n">09</tspan> Planner</text><text class="p2-s" x="205" y="222">plan, 6 min</text><path class="p2-line" d="M267 232V247" marker-end="url(#p2a-pipe)"/><rect class="p2-box" x="195" y="248" width="144" height="48"/><text class="p2-t" x="205" y="268"><tspan class="p2-n">10</tspan> Engineer</text><text class="p2-s" x="205" y="286">edit, 8 min</text><path class="p2-line" d="M267 296V311" marker-end="url(#p2a-pipe)"/><rect class="p2-box" x="195" y="312" width="144" height="48"/><text class="p2-t" x="205" y="332"><tspan class="p2-n">11</tspan> VM check</text><text class="p2-s" x="205" y="350">3 kinds of checks</text><path class="p2-line" d="M267 360V375" marker-end="url(#p2a-pipe)"/><rect class="p2-box" x="195" y="376" width="144" height="48"/><text class="p2-t" x="205" y="396"><tspan class="p2-n">12</tspan> Hand reading</text><text class="p2-s" x="205" y="414">vs official fix</text><path class="p2-line" d="M267 42V55" marker-end="url(#p2a-pipe)"/>
<path class="p2-line-sig" d="M145 400H166V80H194" marker-end="url(#p2a-pipe-s)"/>
<text class="p2-s p2-sig-t" transform="translate(183 240) rotate(-90)" text-anchor="middle">round 1: the 4 real findings</text>
<path class="p2-line" d="M267 424V439" marker-end="url(#p2a-pipe)"/>
<text class="p2-s" x="267" y="456" text-anchor="middle"><tspan class="p2-n">10</tspan> of 13 hold up</text>
</svg>
<figcaption>The 12 steps. The 4 real findings from step 6 became the tickets of the first patching round; the second round used tickets written from my notes.</figcaption>
</figure>

### Finding

1. Slicing. A whole file does not fit a useful session in a 16K window, so each file is cut into slices
   of whole functions, about 150 lines each. A slice also carries the file's imports, constants and the
   signatures of the other functions, so the model knows what exists around it.
2. The audit (auditor). One session per slice, with the code pasted in and no tools at all. Its job is to
   follow each risky value back to where it comes from and report it only if an attacker controls it.
   Output is one line per finding, in a fixed format: file, function, kind of flaw, and one sentence that
   must quote an exact piece of the code, so the claim can be checked. Each slice gets 8 minutes and 1
   retry if it gives no answer, and the whole audit runs 3 times, because the same slice can give
   different findings each run. This is the step that produced the 40 findings.
3. A first score, by keywords. Each finding is matched against the answer key: right function, right
   kind of flaw, right words. This is only a fast sift. It overcounts, because the model sometimes names
   the right function for the wrong reason and the keywords cannot tell. The real score is step 6.
4. The proof (prover). For each finding, a session gets the claim and the code and writes a small Python
   script that should trigger the flaw, ending in an assert that only passes if the attack worked. The
   harness then does 3 things with it. It screens the script, so it can only import the library and a
   short list of standard modules. It runs it against the real vulnerable library in the VM. And if the
   assert passes, it runs it again with the reported function switched off: if the script still passes,
   it was not that function, and the proof does not count. The model gets 2 tries, with the error from
   the first one.
5. The proof read (reader). A passing script is not enough, because a script can cheat. The best way I
   can put it: if someone gets into your house because the script handed them your exact key, that is
   not a break-in. The reader session gets the script and decides between 3 answers: it is a real attack,
   it only shows normal behaviour, or it staged the outcome itself, like inserting the database row that
   is the result, or giving the attacker a secret they could not have. Only "real attack" goes on.
6. Hand reading. Every proved finding is checked against the fixed release: it is real if the
   maintainers changed that behaviour in the fix.

### Fixing

7. The ticket. One line: the file, the function, the kind of flaw, and one sentence of what happens.
8. The scout (scout) reads the files and writes notes on what the ticket touches. 5 minutes, read-only tools.
9. The planner (planner) writes the plan from the ticket and the notes. 6 minutes, read-only.
10. The engineer (engineer) edits a copy of the file with edit tools. 8 minutes, and up to 2 tries.
11. The check, in the VM. Described in the patching section below.
12. Hand reading against the official fix.

I also built 2 more steps that are not in any of the numbers here: a second-opinion checker, which the
first post covered and which did not work as a filter, and a step that lets the model open the callers of
a function it names, for flaws that cross functions. Both are parked until a measured miss calls for them.

### Credit to Vidoc

A lot of my thinking here came from Vidoc Security's research posts on finding real bugs with public
models, especially [reproducing Anthropic's Mythos findings](https://blog.vidocsecurity.com/blog/we-reproduced-anthropics-mythos-findings-with-public-models),
[the php2shell test](https://blog.vidocsecurity.com/blog/can-your-ai-at-home-find-php2shell) and
[the Jev post](https://blog.vidocsecurity.com/blog/jev-is-cheap-but-not-good-for-security). From them I
took 2 things that are now in the pipeline: every finding has to quote an exact piece of the code, and
the score tracks "right function" and "right reason" separately, because they saw the same right line,
wrong reason problem I did. I also tried their approach of having the model write 3 attack stories before
it calls code safe. On my 27B it did not find more, and it took 2.5 times as long with 5 times the noise,
so it is set aside for now. Their setups are tool-using agents that read whole codebases, which is a
different shape from my sliced pipeline, so a lot of what they do does not fit in 16 GB. It still shaped
how I think about all of this.

## Making the model prove it

Last time, every finding had to be read by a person, and there were a lot of them. A second model opinion
did not help. I tested a few models in different roles to see if one could act as a filter, and for my
use case none of them could: they accepted most of what they were shown and threw out real findings.

So the proof steps above are the answer to that: the model does not get believed, it has to break in.

The scripts run in a virtual machine. It is a VMware Workstation VM running Ubuntu Server, with a snapshot
taken right after setup, and the harness rolls it back to that snapshot before every single script. So
nothing a script does survives to the next one. The library code I download never runs on my own PC.
That is a rule I set early, and it costs some speed, but I am running code a model wrote against code I
downloaded, so I am not compromising on it. It is a quick and dirty setup for now: the VM does not update
itself, which it will need to at some point, but I have not automated that yet.

Across the 3 rounds of unseen cases, the audit produced 40 findings that went into the proof step. 13
came out proved and read as a real attack. Then I checked each of those 13 against the fixed release. 4
were real.

<figure class="p2-fig">
<svg viewBox="0 0 340 164" width="100%" role="img" aria-labelledby="p2-fun-t">
<title id="p2-fun-t">Proof funnel across the 3 rounds: 40 findings went into the proof step, 13 came out proved and read as a real attack, and 4 of those were real when checked against the fixed release.</title>
<text class="p2-s" x="1" y="16"><tspan class="p2-n">40</tspan> findings went into the proof step</text><rect class="p2-bar-1" x="1" y="24" width="338.0" height="24"/><text class="p2-s" x="1" y="74"><tspan class="p2-n">13</tspan> proved, read as a real attack</text><rect class="p2-bar-2" x="1" y="82" width="109.8" height="24"/><text class="p2-s" x="1" y="132"><tspan class="p2-n">4</tspan> real, against the fixed release</text><rect class="p2-bar-3" x="1" y="140" width="33.8" height="24"/>
</svg>
<figcaption>From 40 findings to 4 real ones, bars to scale.</figcaption>
</figure>

| Round | Proved | Real |
|---|---|---|
| 1 | 2 | 1 |
| 2 | 8 | 1 |
| 3 | 3 | 2 |
| Total | 13 | 4 |

So going from 40 findings to read down to 13 is the "fewer false positives" part, and it is a real
improvement. But 9 of those 13 are still not real, mostly true behaviour that the maintainers did not
consider a bug, or hardening remarks. And 2 of the 4 real ones are uncaught exceptions, the kind of bug
that crashes a request rather than lets someone in, so their severity is lower.

I had set myself a bar before any of this: 1 real finding in 5 proved, on at least 10 unseen cases. **4 in
13** is above that line, but I am not calling it met. With 13 findings, the real hit rate could be anywhere
between 13% and 58%, so the sample is too small to say more than that.

<figure class="p2-fig">
<svg viewBox="0 0 340 112" width="100%" role="img" aria-labelledby="p2-rate-t">
<title id="p2-rate-t">The real hit rate on a scale from 0 to 100%. My bar was 1 real finding in 5 proved. The result, 4 in 13, sits above that bar, but with 13 findings the real rate could be anywhere between 13% and 58%, a range that reaches below the bar.</title>
<rect class="p2-band" x="51.6" y="32" width="144.0" height="28"/>
<path class="p2-line" d="M10 66H330"/>
<path class="p2-line" d="M10 62V70M330 62V70"/>
<path class="p2-dash" d="M74.0 26V88"/>
<circle class="p2-dot" cx="108.5" cy="46" r="6"/>
<text class="p2-s" x="108.5" y="22" text-anchor="middle"><tspan class="p2-n">4</tspan> in 13</text>
<text class="p2-s" x="51.6" y="82" text-anchor="middle">13%</text>
<text class="p2-s" x="195.6" y="82" text-anchor="middle">58%</text>
<text class="p2-s" x="10" y="82">0%</text>
<text class="p2-s" x="330" y="82" text-anchor="end">100%</text>
<text class="p2-s" x="74.0" y="104" text-anchor="middle">bar: 1 in 5</text>
</svg>
<figcaption>The shaded band is where the real rate could be with only 13 findings. It reaches below the bar.</figcaption>
</figure>

I want to push that rate up. But a local model on 16 GB of VRAM finding valid bugs in real libraries, on
flaws it never read about, is impressive to me already. And it only costs time and electricity. Nobody
else sees what I am running, so from an attacker's perspective, you can dig a lot in the shadows before
you ever do anything in public.

## Patching real code

Last time I said patching real code was not tested yet. Now it is.

The ticket and the 3 roles are steps 7 to 10 above. The model never sees the proof, the checks, or the
official fix.

Then the edited file goes into the VM, on top of the real vulnerable library, and 3 kinds of checks run:

- Things that must still work. These are examples of the library's normal job, written as input and
  expected output, and they have to pass before and after the patch. For example, semver is a library
  that compares version numbers. One of its flaws was in the function that compares the pre-release part
  of a version, like the "alpha.2" in 1.0.0-alpha.2. Numbers in there have to compare as numbers, not as
  text, otherwise "alpha.10" would sort before "alpha.2". So a check is: 1.0.0-alpha.2 is lower than
  1.0.0-alpha.10. A patch that fixes the flaw but breaks that is not a fix. For the token libraries the
  same idea looks like: a token signed with the right key still decodes, and one signed with the wrong
  key is still refused.
- The proof, which must now fail.
- A second attack of the same kind that the model never sees. If its first patch fails this one, the
  feedback only says "a second attack of the same kind still works", nothing more.

The model gets 2 tries. After that, every patch is read against the official fix, line by line.

<figure class="p2-fig">
<svg viewBox="0 0 340 452" width="100%" role="img" aria-labelledby="p2-vm-t">
<title id="p2-vm-t">The patch check in the VM. The edited file sits on top of the real vulnerable library. 3 kinds of checks run: things that must still work must pass, the proof must now fail, and a held-back second attack of the same kind must fail. If all pass, the patch goes to hand reading; if not, the model gets feedback, 2 tries in all.</title>
<defs><marker id="p2a-vm" viewBox="0 0 8 8" refX="7.5" refY="4" markerWidth="8" markerHeight="8" markerUnits="userSpaceOnUse" orient="auto"><path d="M0 0L8 4L0 8z" class="p2-head"/></marker></defs>
<text class="p2-k" x="2" y="14">THE VM</text>
<rect class="p2-frame" x="1" y="22" width="338" height="342"/>
<rect class="p2-box-sig" x="12" y="36" width="316" height="38"/>
<text class="p2-t" x="170" y="60" text-anchor="middle">edited file (the patch)</text>
<rect class="p2-box-solid" x="12" y="74" width="316" height="38"/>
<text class="p2-t p2-on-solid" x="170" y="98" text-anchor="middle">the real vulnerable library</text>
<text class="p2-k" x="12" y="146">3 KINDS OF CHECKS</text>
<text class="p2-k" x="293" y="146" text-anchor="middle">MUST</text>
<rect class="p2-box" x="12" y="160" width="316" height="50"/><text class="p2-t" x="22" y="181"><tspan class="p2-n">1</tspan> Still works</text><text class="p2-s" x="22" y="199">1.0.0-alpha.2 &lt; 1.0.0-alpha.10</text><rect class="p2-pill-pass" x="268" y="174" width="50" height="22" rx="11"/><text class="p2-s p2-pill-t" x="293" y="189" text-anchor="middle">pass</text><rect class="p2-box" x="12" y="220" width="316" height="50"/><text class="p2-t" x="22" y="241"><tspan class="p2-n">2</tspan> The proof</text><text class="p2-s" x="22" y="259">from step 4</text><rect class="p2-pill-fail" x="268" y="234" width="50" height="22" rx="11"/><text class="p2-s p2-pill-t" x="293" y="249" text-anchor="middle">fail</text><rect class="p2-box" x="12" y="280" width="316" height="50"/><text class="p2-t" x="22" y="301"><tspan class="p2-n">3</tspan> Held-back attack</text><text class="p2-s" x="22" y="319">same kind, never shown</text><rect class="p2-pill-fail" x="268" y="294" width="50" height="22" rx="11"/><text class="p2-s p2-pill-t" x="293" y="309" text-anchor="middle">fail</text>
<path class="p2-line" d="M85 364V387" marker-end="url(#p2a-vm)"/>
<path class="p2-line" d="M255 364V387" marker-end="url(#p2a-vm)"/>
<rect class="p2-box" x="1" y="388" width="164" height="62"/>
<text class="p2-t" x="12" y="410">all 3 right</text>
<text class="p2-s" x="12" y="430">to hand reading</text>
<rect class="p2-box" x="175" y="388" width="164" height="62"/>
<text class="p2-t" x="186" y="410">a check fails</text>
<text class="p2-s" x="186" y="430">feedback, try 2</text>
</svg>
<figcaption>The patch check. The model never sees the proof, the checks or the official fix, and gets 2 tries.</figcaption>
</figure>

<div class="p2-callout" role="note">


About that reading, since it decides the headline number. Claude, which I use to build and run this
bench, read each patch against the maintainers' fix and judged whether it closes the hole without
breaking anything. I use it for this step because it is a stronger model than the Qwen one I am testing,
so it works as a final level of audit on my work and on the pipeline's. It is careful, and it caught 2
patches my automatic checks passed. But it is not a maintainer of these libraries, and neither am I. So
"holds up" here means: it stops the reported attack and the variant, it keeps the library's normal
behaviour, and on a careful read it is a fix the maintainers could accept, even when it is narrower than
theirs. It does not mean it would have been merged as written.

</div>

This step does not need Claude. You can do it by hand, or have a local model assist you with it, if you
want the whole thing to stay local.

I ran it in 2 rounds. The first round was the 4 real findings from above, with the model's own finding as
the ticket. The second round was 9 flaws the model never found at all, with the ticket written from my
own notes on each flaw. (There was a 10th, but its fix needs a new hook in the library's interface, so it
is a feature to design rather than a patch, and I left it out.)

| | Flaws | Checks passed | Holds up when read |
|---|---|---|---|
| Round 1, its own findings | 4 | 4 | 4 |
| Round 2, flaws it never found | 9 | 8 | 6 |
| Total | 13 | 12 | 10 |

<figure class="p2-fig">
<svg viewBox="0 0 340 228" width="100%" role="img" aria-labelledby="p2-patch-t">
<title id="p2-patch-t">Patching results, one square per flaw. Round 1, its own findings: 4 flaws, all 4 passed the checks and all 4 hold up. Round 2, flaws it never found: 9 flaws, 8 passed the checks, 6 hold up; 2 passed every check and still did not hold up, 1 failed the checks. Total: 13 flaws, 12 passed, 10 hold up.</title>
<text class="p2-s" x="1" y="16">Round 1, its own findings</text>
<rect class="p2-cell-up" x="1" y="26" width="22" height="22"/><rect class="p2-cell-up" x="29" y="26" width="22" height="22"/><rect class="p2-cell-up" x="57" y="26" width="22" height="22"/><rect class="p2-cell-up" x="85" y="26" width="22" height="22"/>
<text class="p2-s" x="1" y="78">Round 2, flaws it never found</text>
<rect class="p2-cell-up" x="1" y="88" width="22" height="22"/><rect class="p2-cell-up" x="29" y="88" width="22" height="22"/><rect class="p2-cell-up" x="57" y="88" width="22" height="22"/><rect class="p2-cell-up" x="85" y="88" width="22" height="22"/><rect class="p2-cell-up" x="113" y="88" width="22" height="22"/><rect class="p2-cell-up" x="141" y="88" width="22" height="22"/><rect class="p2-cell-chk" x="169" y="88" width="22" height="22"/><rect class="p2-cell-chk" x="197" y="88" width="22" height="22"/><rect class="p2-cell-fail" x="225" y="88" width="22" height="22"/>
<path class="p2-line-sig" d="M169 116V122H219V116"/>
<text class="p2-s" x="169" y="140">passed every check,</text>
<text class="p2-s" x="169" y="156">still did not hold up</text>
<rect class="p2-cell-up" x="1" y="178" width="14" height="14"/>
<text class="p2-s" x="21" y="190">holds up</text>
<rect class="p2-cell-chk" x="117" y="178" width="14" height="14"/>
<text class="p2-s" x="137" y="190">checks only</text>
<rect class="p2-cell-fail" x="1" y="204" width="14" height="14"/>
<text class="p2-s" x="21" y="216">failed the checks</text>
</svg>
<figcaption>One square per flaw: <strong>13</strong> flaws, <strong>12</strong> passed the checks, <strong>10</strong> hold up.</figcaption>
</figure>

Each patch took between 5 and 38 minutes, most of them between 8 and 23. 4 of the 10 patches that hold up
are the same as the official fix line for line. Others take a different route that still closes the
hole, and a couple are narrower than the official fix. One example: the model fixed an Authlib key check
by stripping leading whitespace before it, where the maintainers check for a key marker anywhere in the
value. Both stop the reported attack. Only one of them stops someone putting a line of text before the
key.

## Cutting the reviewer

The other promise was a quicker pipeline. The audit side is still slow, and honestly, I think that is
fine. My intuition is that finding a bug, especially a critical one, will always need more time from a
model than patching it does, so I would rather give the audit the time it needs than rush it. The
patching side is where I found something to cut.

The pipeline had a reviewer after the engineer, a fresh session that reads the change and says pass or
fail. In my setup it never decided anything, because the checks decide. I kept it to measure it. Over 15
rounds of patching it never once said fail. 8 times it gave no answer at all: 7 times it ran out of its
time, and once it replied without a verdict. The one time it disagreed with the checks, it approved a
patch the checks had rightly rejected. And it was using about **30%** of the total patching time.

So the reviewer was either saying yes, or using all of its time without answering. Only once did it help:
on one Authlib flaw it spotted the second place the bug lived, then ran out of time before saying so.
Across all the runs where it never influenced a single decision, that is not enough to keep it, so I
removed it from the patch flow completely. Unless I see a reason to bring it back, it stays out.

## Traps that cost me time

### An 8-bit cache that hurt the findings

When I was trying to improve speed, I tried storing the model's cache in 8 bits instead of 16. Per token
it was faster. But the findings were much worse: it found the right flaw **3 times out of 21**, where the
16-bit cache found it **17** times. 90 of 104 sessions ended with the model repeating itself until the
server cut it off, against 0 of 57 at 16 bits, same model, same prompts, same files. All that looping
meant the full run actually took longer, 4.3 hours against 2.0. The 8-bit cache stays off.

### Smaller ones

- My patching flow briefly fed crash output straight back to the model. A Python crash report quotes the
  test script's own lines, which could have shown it the held-back attack. It never happened, but it
  could have. It now gets the name of the error only.
- A session that ran out of time was being counted as an error. Nothing was crashing, the logs just said
  so, and I spent time looking for a problem that was not there.

## What comes next

I want to keep pushing this pipeline to its limits and see how far it can go. Soon I will give it a
narrower task and a specific attack vector to go after, instead of asking it to find anything wrong in a
file.

Honestly, I did not expect the patching to go this well on a 27B model on a gaming card. **10** fixes that
hold up out of **13** on real library code is more than I would have guessed a few weeks ago. But 2 patches
passed every check I wrote and still did not hold up, so if you build something like this, read what it
hands you, even when the tests are green.

If you are running anything similar, I would like to hear how you check the patches your models write,
and what fooled you. All feedback is welcome.

