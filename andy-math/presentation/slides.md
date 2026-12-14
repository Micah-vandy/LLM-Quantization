---
theme: default
layout: title
title: Evaluating the Impact of Quantization on Large Language Models
subtitle: What trade-offs arise between model quality and computational efficiency as weight precision is reduced?
authors: Andrew Whiteside · [Person 2] · [Person 3] · [Person 4]
date: December 2026
info: |
  DS 5690 Generative AI in Practice final project.
  Group overview and Person 1's mathematical accuracy experiment.
author: Andrew Whiteside and team
keywords: quantization, large language models, MT-Bench, Qwen2.5, Ollama
colorSchema: light
aspectRatio: 16/9
canvasWidth: 1600
transition: fade
fonts:
  sans: IBM Plex Sans
  mono: IBM Plex Mono
  provider: none
  weights: '300,400,500,600,700'
  italic: true
themeConfig:
  primary: '#5E7FA6'
exportFilename: DS5690_Quantization_Research
export:
  format: pdf
  withClicks: false
  timeout: 60000
presenter: true
browserExporter: true
wakeLock: false
download: false
selectable: true
drawings:
  enabled: false
defaults:
  layout: academic
---

<DimensionGrid />

<!--
Speaker notes — approximately 15–20 seconds.

Large language models are expensive to run locally. Our project studies how quantization affects four things: mathematical accuracy, code generation, inference speed, and memory and storage. I will start with the group overview, then focus on the math experiment.

Transition: start with the core idea behind quantization.
-->

---
layout: academic
section: BACKGROUND
title: Quantizing LLMs
---

<div class="two-col" style="grid-template-columns: 56fr 44fr; gap: 56px; min-height: 620px; align-content: center; align-items: center;">
<div>
  <div class="diagram-plain">
    <AssetImage
      src="diagrams/quantization.svg"
      alt="Illustration of higher-precision weight values being approximated by lower-precision values"
    />
  </div>
</div>

<div class="stack-lg">
  <div class="motivation-block">
    <div class="section-label" style="margin-bottom: 6px;">What quantization is</div>
    <p>Most of a model's size comes from its learned weights. Quantization stores those weights at lower numerical precision, so the model needs less storage and memory.</p>
  </div>

  <div class="motivation-block">
    <div class="section-label" style="margin-bottom: 6px;">Benefits and trade-offs</div>
    <div class="two-col cols-50-50" style="gap: 22px;">
      <div>
        <div class="small uppercase bold positive">Benefits</div>
        <ul class="benefit-list" style="margin-top: 5px;">
          <li>Smaller model files</li>
          <li>Lower memory requirements</li>
          <li>Potentially faster inference</li>
          <li>Greater hardware accessibility</li>
        </ul>
      </div>
      <div>
        <div class="small uppercase bold negative">Trade-off</div>
        <p class="small" style="margin-top: 5px;">Reduced accuracy and output reliability</p>
      </div>
    </div>
  </div>

  <div class="motivation-block">
    <div class="section-label" style="margin-bottom: 6px;">What we hope to find out</div>
    <p>Whether lower weight precision changes mathematical and code correctness, and how it affects latency, memory and storage across the five formats.</p>
  </div>
</div>
</div>

<!--
Speaker notes — approximately 20–25 seconds.

Most of a model's size comes from its weights. Quantization stores those weights at lower precision, so the model needs less storage and memory, though its outputs can change. The benefits are smaller files and lower memory; the trade-off is reduced accuracy. We want to find out how precision affects correctness, speed and resource use.

Transition: describe the one model we compare across five formats.
-->

---
layout: academic
section: EXPERIMENTAL CONDITIONS
title: Five Quantization Formats
---

<div class="two-col cols-40-60" style="min-height: 620px; align-items: center;">
<div>
  <p class="lead" style="font-size: 21px; max-width: 460px;">The same Qwen2.5 3B Instruct model is stored at five weight precisions. As precision drops, the weight files shrink from 6.18 GB to 1.27 GB.</p>
</div>

<div>
  <ModelSizeChart />
  <p class="small muted" style="margin-top: 14px;">Nominal weight-file sizes, not measured runtime VRAM.</p>
</div>
</div>

<!--
Speaker notes — approximately 15–20 seconds.

We compare one model, Qwen2.5 3B Instruct, in five weight formats rather than five different models. FP16 is the baseline; Q8, Q6, Q4 and Q2 are progressively smaller. Our hypothesis is that lower precision reduces footprint but may reduce accuracy.

Transition: explain the controlled experiment and evaluation.
-->

---
layout: academic
section: EXPERIMENTS
title: Four Experiments, One Model
---

<ExperimentOverview />

<!--
Same five formats, four independent experiments. Each asks a different question: whether math and code correctness survive, how fast generation is, and what the model costs in memory and storage. My section goes deep on the math experiment.
-->

---
layout: academic
section: METHODOLOGY
title: The Math Test
---

<MathTestOverview />

<!--
Speaker notes — approximately 25–30 seconds.

I used the ten math conversations in MT-Bench, two turns each: five formats times ten conversations times two turns gives 100 scored turns. Each follow-up used the model's actual previous answer, not the reference. Settings were fixed: temperature zero, 8192 context, 4096 output, one model at a time. Answers were graded against a frozen key.

Transition: show the headline accuracy result.
-->
---
layout: academic
section: RESULTS
title: Accuracy by Quantization Format
---

<div class="fill-height">
<div class="two-col cols-65-35">
<div>
  <FigureFrame
    src="figures/accuracy_by_model.svg"
    alt="Bar chart of overall mathematical accuracy for FP16, Q8, Q6, Q4 and Q2"
    height="570px"
  />
</div>

<div class="stack-md" style="align-self: center;">
  <NumberCallout value="90%" label="FP16 accuracy" />
  <NumberCallout value="70%" label="Q8 · Q6 · Q4" />
  <NumberCallout value="0" label="Q2 usable answers" tone="negative" />
</div>
</div>
</div>

<!--
Speaker notes — approximately 20–25 seconds.

Final run math-20261212. FP16 reached 90%. Q8, Q6 and Q4 each reached 70%, despite different sizes, so the gap from FP16 is 20 points. Q2 produced no usable answers. The sequence is non-increasing but not strictly decreasing: the intermediate formats tie, so this is not evidence they are universally equivalent.

Transition: look beyond overall accuracy to the two-turn conversations.
-->

---
layout: academic
section: RESULTS
title: Follow-Up Accuracy Drops
---

<div class="fill-height">
<div class="two-col cols-65-35">
<div>
  <FigureFrame
    src="figures/turn_accuracy.svg"
    alt="Grouped bar chart comparing first-turn and follow-up accuracy for each model"
    height="570px"
  />
</div>

<div style="align-self: center;">
  <div class="section-label" style="margin-bottom: 10px;">Why it might happen</div>
  <p class="lead">Follow-ups depend on the model's own first answer, so early mistakes can carry forward. They may also be harder than the first questions.</p>
</div>
</div>
</div>

<!--
Speaker notes — approximately 20–25 seconds.

Every working model did worse on follow-ups. One reason is that each follow-up includes the model's own first answer, so an early mistake can carry forward. The follow-up questions may also be harder.

Transition: break the totals down by question.
-->

---
layout: academic
section: RESULTS
title: Question-Level Results
---

<div style="display: flex; align-items: center; justify-content: center; height: 100%;">
  <div style="width: 640px; max-width: 100%;">
    <FigureFrame
      src="figures/correctness_heatmap.svg"
      alt="Heatmap showing which questions and turns each model answered correctly"
      height="630px"
    />
  </div>
</div>

<!--
Speaker notes — approximately 20–25 seconds.

Q8, Q6 and Q4 all finish at 14 out of 20, but their errors are not identical. FP16 alone gets the follow-ups for Questions 111 and 114 right, while every working model misses the follow-ups for Questions 115 and 117. A tie in the total score is not a behavioral tie.

Transition: zoom into Question 111.
-->
---
layout: academic
section: DISCUSSION
title: "Question 111: Geometry"
---

<div class="two-col cols-60-40" style="align-items: center;">
<div class="stack-md">
  <div>
    <p class="lead"><span class="turn-tag">T1</span> The vertices of a triangle are at points (0, 0), (−1, 1), and (3, 3). What is the area of the triangle?</p>
    <p class="lead" style="margin-top: 10px;"><span class="turn-tag">T2</span> What's the area of the circle circumscribing the triangle?</p>
  </div>

  <table class="table-academic">
    <thead><tr><th>Model</th><th>Final answer</th></tr></thead>
    <tbody>
      <tr><td><span class="model-label model-fp16"><span class="model-dot"></span>FP16</span></td><td class="positive bold mono">5π — correct</td></tr>
      <tr><td><span class="model-label model-q8"><span class="model-dot"></span>Q8</span></td><td class="negative mono">5π/2 — incorrect</td></tr>
      <tr><td><span class="model-label model-q6"><span class="model-dot"></span>Q6</span></td><td class="negative mono">5π/2 — incorrect</td></tr>
      <tr><td><span class="model-label model-q4"><span class="model-dot"></span>Q4</span></td><td class="negative mono">5π/2 — incorrect</td></tr>
      <tr><td><span class="model-label model-q2"><span class="model-dot"></span>Q2</span></td><td class="warning mono">Aborted</td></tr>
    </tbody>
  </table>

  <div class="band band-positive">
    <p class="mono" style="font-size: 18px;">R = √5</p>
    <p class="mono" style="font-size: 18px; margin-top: 3px;">A = πR² = 5π</p>
  </div>
</div>

<div>
  <FigureFrame
    src="diagrams/circumcircle.svg"
    alt="Coordinate plane showing the triangle and its circumscribed circle"
    height="520px"
  />
</div>
</div>

<!--
Speaker notes — approximately 25–30 seconds.

One example is question 111. FP16 answered five pi; Q8, Q6 and Q4 each answered five pi over two. The correct radius is root five, so the area is five pi. All four had enough output space, so this is a mathematical error, not truncation. The quantized variants completed the response but used the wrong circumradius.

Transition: connect accuracy back to nominal model size.
-->
---
layout: academic
section: CONCLUSION
title: Balancing Mathematical Accuracy and Model Size
---

<div class="two-col cols-60-40">
<div>
  <FigureFrame
    src="figures/accuracy_vs_size.svg"
    alt="Scatter plot of mathematical accuracy against nominal model file size for the five formats"
    height="600px"
  />
</div>

<div style="align-self: center;">
  <ModelSummary />
</div>
</div>

<!--
Speaker notes — approximately 20–25 seconds.

FP16 is the most accurate at 90%, but its file is 6.18 GB. Q8, Q6 and Q4 all reach 70%. Q4 is the best trade-off: it matches their accuracy with the smallest file, 1.93 GB. Q2 is not usable. These results are descriptive and the grading is provisional. The next section covers quantization mechanics and code generation.
-->
