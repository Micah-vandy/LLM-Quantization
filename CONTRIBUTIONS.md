# Team contributions

| Member | Experiment | Other responsibility | What they did |
| --- | --- | --- | --- |
| Andrew | Math accuracy | Introduction and background research | Tested all five versions on the 10 MT-Bench math conversations, graded the answers against a fixed answer key, and wrote the math results, charts, report, and presentation section ([experiments/math/](experiments/math/)) |
| Kevin | Code correctness | Quantization theory and technical citations | Tested all five versions on the 164 HumanEval coding problems, ran each answer against its tests, found that Ollama's Q2 file is broken, and wrote the quantization theory section ([docs/quantization-theory.md](docs/quantization-theory.md)) |
| Micah | Generation speed | Repository organization and setup instructions | Set up the repository and shared prompts, timed 1,200 requests across all five versions, and wrote the speed report, charts, and run instructions ([experiments/speed/](experiments/speed/README.md)) |
| Elizabeth | RAM, GPU memory, and storage | Sources, licenses, and presentation organization | Measures how much RAM, GPU memory, and storage each of the five versions needs |

Each member owns their implementation, evaluation, results, figures, discussion, limitations, and presentation section. The team jointly interprets trade-offs and writes conclusions.

## Completed-work log

Record actual work here; planned ownership is not evidence of completed contributions.

| Date | Contributor | Completed work | Commit or pull request |
| --- | --- | --- | --- |
| 2026-12-14 | Micah’s section (Codex-assisted implementation) | Implemented local speed runner, model checks, analysis/plots, software tests, laptop instructions, and presentation outline. | [Speed experiment](experiments/speed/README.md) |
| 2026-12-14 | Micah (@Micah-vandy) | Ran the GPU benchmark locally and supplied the full results. With Codex assistance, analyzed completion and paired timings, checked the 80-prompt comparison, prepared the figures and report, and documented reproduction. | [Report and data](results/speed/README.md) · [Analysis code](experiments/speed/reproduce.py) |
| 2026-12-13 | Kevin | Built the HumanEval code testing pipeline in `experiments/coding/`. It downloads the problems, has each model write its answers through Ollama, runs the code against the tests in a contained process, and scores and graphs the results. I checked that it works by running the official correct answers, which all passed 164 out of 164. | [Coding experiment](experiments/coding/README.md) |
| 2026-12-13 | Kevin | Wrote the quantization theory section, which covers how quantization works, the GGUF formats, and the technical citations. | [Quantization theory](docs/quantization-theory.md) |
| 2026-12-13 | Kevin | Ran the full HumanEval experiment across all 164 problems for each of the five versions. I found that Ollama's `qwen2.5:3b-instruct-q2_K` file only outputs garbage and confirmed that Qwen's official Q2_K file works. I also wrote the coding results and discussion and the quantization background in the main README, and split the README's Results, Discussion, and Limitations into a section for each person. | [Coding results](experiments/coding/README.md) |
| 2026-12-14 | Andrew | Built and ran the math accuracy experiment on the 10 MT-Bench math conversations (20 questions per version). Graded each answer against a fixed answer key, analyzed the results, made the charts, and wrote the report and presentation section. | [Math experiment](experiments/math/README.md) · [Results](experiments/math/math/RESULTS.md) |
| 2026-12-14 | Kevin | Merged Micah's speed results and Andrew's math results into the main README, and added the team roles section. | [README](README.md) |
| 2026-12-14 | Elizabeth | Measured memory and storage across five versions and five context lengths, documented the results, and updated sources and licenses. | [Memory experiment](experiments/memory/README.md) · [Sources](docs/sources.md) |
