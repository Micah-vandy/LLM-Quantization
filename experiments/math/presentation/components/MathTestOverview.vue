<script setup lang="ts">
import AssetImage from './AssetImage.vue'
import ParameterIcon from './ParameterIcon.vue'
</script>

<template>
  <div class="math-test">
    <div class="math-test-top">
      <div class="test-summary">
        <div class="section-label">Problems</div>
        <div>
          <div class="count-value">10</div>
          <div class="count-label">from MT-Bench</div>
        </div>
      </div>

      <div class="turn-summary">
        <div class="section-label">Conversation flow</div>
        <div class="turn-flow">
          <div class="turn-step">
            <div class="turn-kicker"><ParameterIcon name="turns" /> TURN 1</div>
            <p>Model answers the original problem.</p>
          </div>
          <div class="turn-arrow">→</div>
          <div class="turn-step is-focus">
            <div class="turn-kicker"><ParameterIcon name="turns" /> TURN 2</div>
            <p>Model sees its own answer and a follow-up.</p>
          </div>
        </div>
      </div>
    </div>

    <div class="example-grid">
      <div class="example-card">
        <div class="example-head">Example 1 · Geometry <span class="mono">111</span></div>
        <div class="example-body">
          <div class="example-text">
            <div class="example-turn"><span class="turn-tag">T1</span> The vertices of a triangle are at (0, 0), (−1, 1), and (3, 3). What is the area of the triangle?</div>
            <div class="example-turn"><span class="turn-tag">T2</span> What's the area of the circle circumscribing the triangle?</div>
          </div>
          <div class="example-figure">
            <AssetImage src="diagrams/example-geometry.svg" alt="Triangle with its circumscribed circle" />
          </div>
        </div>
      </div>

      <div class="example-card">
        <div class="example-head">Example 2 · Inequalities <span class="mono">117</span></div>
        <div class="example-body">
          <div class="example-text">
            <div class="example-turn"><span class="turn-tag">T1</span> How many integers are in the solution of the inequality <span class="mono">|x + 5| &lt; 10</span>?</div>
            <div class="example-turn"><span class="turn-tag">T2</span> What about <span class="mono">|x + 10| &lt; 5</span>?</div>
          </div>
          <div class="example-figure">
            <AssetImage src="diagrams/example-inequality.svg" alt="Number lines for the two inequality turns" />
          </div>
        </div>
      </div>
    </div>

    <div class="math-test-bottom">
      <div>
        <div class="section-label">Run settings</div>
        <div class="param-chips">
          <span class="param-chip"><ParameterIcon name="thermometer" /> Temperature 0</span>
          <span class="param-chip"><ParameterIcon name="window" /> 8192 context</span>
          <span class="param-chip"><ParameterIcon name="output" /> 4096 output</span>
        </div>
      </div>

      <div>
        <div class="section-label">Test machine</div>
        <div class="hardware-grid">
          <span class="hardware-item"><ParameterIcon name="gpu" /> RTX 5060 · 8 GB</span>
          <span class="hardware-item"><ParameterIcon name="cpu" /> Ryzen 5 5500</span>
          <span class="hardware-item"><ParameterIcon name="ram" /> 15.5 GiB RAM</span>
          <span class="hardware-item"><ParameterIcon name="os" /> Arch · Ollama 0.40.21</span>
        </div>
      </div>

      <div>
        <div class="section-label">Grading</div>
        <div class="param-chips grading-chips">
          <span class="param-chip"><ParameterIcon name="check" /> 100 answers, binary</span>
          <span class="param-chip"><ParameterIcon name="flag" /> Provisional AI-assisted</span>
        </div>
      </div>
    </div>
  </div>
</template>
