# Team contributions

## Planned ownership

| Member | Experiment | Additional responsibility |
| --- | --- | --- |
| Andrew | Math accuracy | Introduction and background research |
| Kevin | Code correctness | Quantization theory and technical citations |
| Micah (@Micah-vandy) | Generation speed | Repository organization and setup/run instructions |
| Elizabeth | RAM, GPU memory, and storage | Sources, licenses, and presentation organization |

Each member owns their implementation, evaluation, results, figures, discussion, limitations, and presentation section. The team jointly interprets trade-offs and writes conclusions.

## Completed-work log

Record actual work here; planned ownership is not evidence of completed contributions.

| Date | Contributor | Completed work | Commit or pull request |
| --- | --- | --- | --- |


### Kevin
- Built the HumanEval code testing pipeline in `experiments/coding/`. It downloads the problems, has each model write its answers through Ollama, runs the code against the tests in a contained process, and scores and graphs the results with confidence intervals, failure types, and a comparison against FP16. I checked that it works by running the official correct answers, which all passed 164 out of 164.
- Wrote `docs/quantization-theory.md`, which covers quantization theory, the GGUF formats, and the technical citations.
- Ran the full HumanEval experiment across all 164 problems for each of the five versions. I found that Ollama's `qwen2.5:3b-instruct-q2_K` file only outputs garbage and confirmed that Qwen's official Q2_K file works. I also wrote the coding results and discussion and the quantization background in the main README, and split the README's Results, Discussion, and Limitations into a section for each person.
