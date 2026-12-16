# Quantization theory, methods, and citations

This section explains what the five versions of the model are, why quantization saves memory and time, and why it can make the model's answers worse, especially for code and math.

## 1. What quantization is

An AI model is made up of billions of numbers called weights. These weights hold everything the model has learned. In the original FP16 version, each weight is stored very precisely using 16 bits, which takes up 2 bytes of space.

Quantization means storing each weight with fewer bits. Each weight is rounded to the closest value in a short list of allowed values. This is similar to saving a photo at a lower quality: the file gets much smaller, but some detail is lost, and too much compression makes the picture visibly worse.

The basic formula is below. A weight w is converted into a small whole number q, and when the model runs, q is converted back into a weight ŵ that is close to the original.

```
q = clamp( round(w / s) + z,  0, 2^b − 1 )      (quantize)
ŵ = s · (q − z)                                   (dequantize)
```

In this formula s is called the scale and z is called the zero-point (Jacob et al., 2018). The difference between the original weight w and the rebuilt weight ŵ is the error caused by rounding. Each bit that gets removed makes the rounding steps about twice as big, so the error gets about twice as big too. With 8 bits there are 256 possible values to round to, but with 2 bits there are only 4. That is a large loss of detail.

How the scale is picked also matters. If one scale is used for a whole layer of the model, a single very large weight can throw it off and make every other weight less accurate. To fix this, newer methods split the weights into small groups of 16 to 256 and give each group its own scale. This takes up a little extra space, but it makes the rounding much more accurate.

## 2. Why quantize a language model

The main reason is to save memory and storage. A simple way to estimate the size of a model is to multiply the number of weights by the bits per weight and divide by 8. Qwen2.5-3B has about 3.1 billion weights, so it takes about 6.2 GB at 16 bits but only about 1.9 GB at the 5 bits per weight measured for Q4. This is what makes it possible to run these models on a normal laptop.

The second reason is speed. When a model writes an answer, it creates one word piece (called a token) at a time, and for each one it has to read all of its weights from memory. Smaller weights mean less to read, which usually means faster answers. The speed experiment tests this directly. The speedup is not guaranteed, because the computer has to do extra work to convert the quantized weights back into normal numbers.

The last reason is cost. Quantization is one of the main ways people run AI models on their own computers and phones instead of paying for large servers (Gholami et al., 2021).

## 3. Quantization methods

| Method | Main idea | Example papers |
| --- | --- | --- |
| **Quantization-aware training (QAT)** | Simulate the rounding during training so the model learns to handle it | Jacob et al., 2018 |
| **Post-training quantization (PTQ)** | Quantize a finished model without training it again | the next four methods |
| Protecting large values | Keep the few very large values in the activations (the numbers passed between layers) at 16 bits | LLM.int8() (Dettmers et al., 2022) |
| Correcting errors during quantization | Quantize the weights one at a time and adjust the remaining weights to make up for the error | GPTQ (Frantar et al., 2023) |
| Protecting important weights | Find the roughly 1% of weights that matter most and keep them more accurate | AWQ (Lin et al., 2024) |
| Shifting the difficulty | Move the hard-to-quantize large values from the activations into the weights, where they are easier to handle | SmoothQuant (Xiao et al., 2023) |
| **Quantized fine-tuning** | Quantize a finished model to 4 bits, freeze it, and train small added layers (adapters) on top of it. Unlike PTQ, this involves training | QLoRA (Dettmers et al., 2023) |

This project uses post-training quantization. Ollama stores models in the GGUF file format and runs them with llama.cpp. The weights were quantized once, ahead of time, by the publisher of each file, and they are converted back into normal numbers only while the model is running.

## 4. The five versions compared

| Version | File type | How it works | Measured bits per weight* |
| --- | --- | --- | --- |
| FP16 | F16 | The original model, not quantized | 16.02 |
| Q8 | Q8_0 | Weights are put into groups of 32, and each group is stored with 8 bits and one shared scale | 8.52 |
| Q6 | Q6_K | Uses bigger groups of 256 that are split into smaller groups of 16, each with its own scale stored in 8 bits, and stores almost every weight with 6 bits | 6.58 |
| Q4 | Q4_K_M | Stores most weights with 4 bits but keeps some of the most important layers at 6 bits | 5.00 |
| Q2 | Q2_K | Stores most weights with only 2 bits, with a few layers kept higher | 3.30 |

\*Measured in the memory experiment from each file's size. Every quantized version uses more bits than its name suggests because the scales take up space too, and Q4 and Q2 also keep some layers at higher precision. The "K" versions are a newer method from llama.cpp (Gerganov et al.).

As a result, the project does not test one method at different bit widths: Q8 uses a simple method, Q6, Q4, and Q2 use the K-quant method, and Q4 and Q2 also mix different levels of precision across layers. This is listed as a limitation.

## 5. Why code and math were expected to suffer the most

The first reason is that small mistakes add up. The model writes its answer one piece at a time, so if it is slightly off at every step, those small errors build on each other. In code, one wrong character like a missing colon breaks the whole program, while a normal written answer can usually survive a small mistake.

The second reason is that code is graded strictly. A HumanEval answer only counts as correct if it passes every single test, so even a small drop in quality can cause a big drop in the score.

The third reason is that some numbers in the model matter much more than others. Language models produce a few very large values in their activations (Dettmers et al., 2022), and a small share of the weights matter much more than the rest (Lin et al., 2024). With only 2 bits, there are not enough values to store those important weights and the normal ones accurately.

The fourth reason is that most earlier results come from general benchmarks, not code or math. Dettmers and Zettlemoyer (2023) found that the effect of bit width was mostly the same for models from 19 million to 176 billion parameters, except at 3 bits, but they measured general zero-shot tasks. This project checks whether the same pattern holds for code and math on a 3-billion-parameter model.

Overall, earlier research has found that 8 bits is almost as good as the original, around 4 bits loses a little quality, and 3 bits or lower gets much worse. In this project, the coding results followed this pattern down to 4 bits: Q8, Q6, and Q4 all scored within about 2 points of FP16. Math dropped more, from 18 to 14 of 20 questions at 8, 6, and 4 bits, although 20 questions are too few to be sure of the size of that drop. The 2-bit case could not be tested because Ollama's Q2 file appears to be broken.

## 6. Connection to the course

Quantization changes how the model's numbers are stored without changing how the model is built or trained. This makes it a clean way to test how precision affects what a model produces. It also connects to fair evaluation, since every version received the same settings, and to the practical limits of running models, such as memory and speed.

## References

Paper titles are written exactly as they were published.

- Jacob, B. et al. (2018). *Quantization and Training of Neural Networks for Efficient Integer-Arithmetic-Only Inference.* CVPR. arXiv 1712.05877
- Gholami, A. et al. (2021). *A Survey of Quantization Methods for Efficient Neural Network Inference.* arXiv 2103.13630
- Dettmers, T. et al. (2022). *LLM.int8(): 8-bit Matrix Multiplication for Transformers at Scale.* NeurIPS. arXiv 2208.07339
- Frantar, E. et al. (2023). *GPTQ: Accurate Post-Training Quantization for Generative Pre-trained Transformers.* ICLR. arXiv 2210.17323
- Xiao, G. et al. (2023). *SmoothQuant: Accurate and Efficient Post-Training Quantization for Large Language Models.* ICML. arXiv 2211.10438
- Dettmers, T. and Zettlemoyer, L. (2023). *The case for 4-bit precision: k-bit Inference Scaling Laws.* ICML. arXiv 2212.09720
- Dettmers, T. et al. (2023). *QLoRA: Efficient Finetuning of Quantized LLMs.* NeurIPS. arXiv 2305.14314
- Lin, J. et al. (2024). *AWQ: Activation-aware Weight Quantization for LLM Compression and Acceleration.* MLSys. arXiv 2306.00978
- Chen, M. et al. (2021). *Evaluating Large Language Models Trained on Code.* arXiv 2107.03374
- Qwen Team (2024). *Qwen2.5 Technical Report.* arXiv 2412.15115
- Gerganov, G. et al. *llama.cpp* and the GGUF format. https://github.com/ggml-org/llama.cpp
