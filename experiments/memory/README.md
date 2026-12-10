# Memory and storage — Elizabeth

Implementation pending. Coordinate prompt data, context size, output cap, and hardware with the speed experiment.

- Storage: report per-model logical artifact bytes and distinguish this from Ollama's physical disk use, where blobs may be shared. Do not infer storage from the model name.
- RAM: measure the Ollama server/runner processes, not just the Python client. Document baseline, sampling interval, process selection, and sampled peak. Avoid double-counting shared memory.
- GPU memory: on NVIDIA hardware, use an appropriate GPU tool such as nvidia-smi. psutil alone does not report VRAM. State whether values are per process or whole-device and account for the idle baseline.
- Measure unloaded baseline, loaded idle, and inference states where practical. Sampled peaks can miss short spikes.

Storage does not need prompts. Runtime memory depends on context length, cache, GPU offloading, and concurrency as well as weight precision. Record these alongside results and include execution instructions with the eventual script.
