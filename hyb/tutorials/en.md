## experiment — Handing over a training run
Situation: you want a short run with a different learning-rate schedule. (Every line here is an example. Your real lines are yours to write.)

1. Before handing it over (at the top of the prompt)
   Weak:    p: it will probably work                 <- cannot be compared with the result
   Better:  p: val loss drops below today's within 2k steps
            o: if not by 3k steps, go back to the old schedule
            switch the lr schedule to cosine and run 3k steps
   hyb saves the lines and tells the agent to report back in a fixed order.

2. When the agent makes a proposal ("let's also lengthen the warmup")
   m: so the longer warmup is to stop the early divergence?
   The agent answers only what is wrong or missing.

3. When the result arrives
   Read the evidence (log paths, commands run) before the summary. Look under "decisions made for you" for things you never decided.
   u: only one seed was run                          <- a limit of this result you accept; this line closes the unit

4. In a hurry
   s: running without a prediction before the deadline   <- an honest skip beats a made-up line

## literature — Handing over a literature search
Situation: you want related work found and summarised. (Every line here is an example.)

1. Before handing it over
   Weak:    p: there will be lots of good papers
   Better:  p: at most 3 papers from the last 2 years address this exact problem
            o: if there are more than 10, narrow the scope to our setting (indoor scenes)
            find and summarise papers from the last 2 years on this problem

2. When the summary arrives
   m: so line A uses different data, and only line B is directly comparable to ours?
   The agent points out only what is wrong.

3. When the result arrives
   Check each claim's source: read the original / abstract or summary only / from memory. Do not reuse a citation marked "from memory".
   u: only two papers had their numbers checked in the original

## analysis — Handing over analysis code
Situation: statistics and figures for experiment data. (Every line here is an example.)

1. Before handing it over
   Weak:    p: there will be a difference
   Better:  p: condition B has a shorter mean reaction time than A, and the interval of the difference stays above 0
            o: if the interval includes 0, re-check the measurement before collecting more samples
            analyse and plot the reaction times of the two conditions

2. When the result arrives
   Always read "decisions made for you": which data was excluded and which test was chosen. In a notebook, the cell and its execution count are the evidence.
   u: did not check whether the result holds under a different exclusion rule

## proof — Handing over a proof draft
Situation: a draft proof of a lemma. There is no run to check, so following it yourself is almost everything. (Every line here is an example.)

1. Before handing it over
   p: it goes by induction, and the hard part is the boundary term
   prove Lemma 3

2. When the proof arrives (restate the gist in your own words)
   m: induction on n, and the boundary term vanishes by assumption (A2)?
   The agent points out only wrong or missing steps.

3. After reading it
   u: did not follow whether (A2) is really needed in step 4    <- write the step you did not follow
