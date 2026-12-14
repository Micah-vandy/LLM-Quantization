# Quantization theory, methods, and citations — Kevin

This section explains what our five versions of the model are, why shrinking a model saves memory and time, and why it can make the model's answers worse, especially for code and math.

## 1. What quantization is

An AI model is made up of billions of numbers called weights. These weights hold everything the model has learned. In the original FP16 version, each weight is stored very precisely using 16 bits, which takes up 2 bytes of space.

Quantization means storing each weight with fewer bits. To do this, each weight gets rounded to the closest value from a short list of allowed values. It is a lot like saving a photo at a lower quality. The file gets much smaller, but some detail is lost, and if you go too far the picture starts to look blurry.

Here is the basic math behind it. A weight w gets turned into a small whole number q, and when the model runs, q gets turned back into a weight ŵ that is close to the original.

```
q = clamp( round(w / s) + z,  0, 2^b − 1 )      (shrink the weight)
ŵ = s · (q − z)                                   (turn it back)
```

In this formula s is called the scale and z is called the zero-point (Jacob et al., 2018). The difference between the original weight w and the rebuilt weight ŵ is the error caused by rounding. Each bit that gets removed makes the rounding steps about twice as big, so the error gets about twice as big too. With 8 bits there are 256 possible values to round to, but with 2 bits there are only 4. That is a huge loss in detail.

How the scale is picked also matters. If one scale is used for a whole layer of the model, a single very large weight can throw it off and make every other weight less accurate. To fix this, newer methods split the weights into small groups of 32 to 256 and give each group its own scale. This takes up a little extra space, but it makes the rounding much more accurate.

## 2. Why shrink a language model

The main reason is to save memory and storage. A simple way to estimate the size of a model is to multiply the number of weights by the bits per weight and divide by 8. Qwen2.5-3B has about 3.1 billion weights, so it takes about 6.2 GB at 16 bits but only about 1.9 GB at around 4.8 bits. This is what makes it possible to run these models on a normal laptop.

The second reason is speed. When a model writes an answer, it creates one word piece (called a token) at a time, and for each one it has to read all of its weights from memory. Smaller weights mean less to read, which usually means faster answers. Micah's experiment tests this directly. The speedup is not guaranteed though, because the computer has to do extra work to turn the shrunken weights back into normal numbers.

The last reason is cost. Shrinking models is one of the main ways people run AI on their own computers and phones instead of paying for large servers (Gholami et al., 2021).

## 3. Different ways to shrink a model

| Method | Main idea | Example papers |
| --- | --- | --- |
| **Training with rounding (QAT)** | Practice the rounding while the model is being trained so it learns to handle it | Jacob et al., 2018 |
| **Shrinking after training (PTQ)** | Take a model that is already finished and shrink it without training it again | all of the methods below |
| Protecting large values | Keep the few very large numbers at full precision | LLM.int8() (Dettmers et al., 2022) |
| Fixing errors as you go | Shrink the weights one at a time and adjust the rest to make up for the error | GPTQ (Frantar et al., 2023) |
| Protecting important weights | Find the roughly 1% of weights that matter most and keep them more accurate | AWQ (Lin et al., 2024) |
| Balancing the difficulty | Move some of the hard-to-shrink parts into the weights where they are easier to handle | SmoothQuant (Xiao et al., 2023) |
| Training on top of a shrunken model | Freeze a 4-bit model and train small extra pieces on top of it | QLoRA (Dettmers et al., 2023) |

Our project uses shrinking after training. Ollama uses a file type called GGUF and runs it with a program called llama.cpp. The weights were shrunk once ahead of time by whoever made the file, and they only get turned back into normal numbers while the model is running.

## 4. The five versions we compare

| Version | File type | How it works | About how many bits per weight* |
| --- | --- | --- | --- |
| FP16 | F16 | The original model with no shrinking | 16 |
| Q8 | Q8_0 | Weights are put into groups of 32, and each group is stored with 8 bits and one shared scale | about 8.5 |
| Q6 | Q6_K | Uses bigger groups of 256 that are split into smaller groups, each with its own scale, and stores weights with 6 bits | about 6.6 |
| Q4 | Q4_K_M | Stores most weights with 4 bits but keeps some of the most important layers at 6 bits | about 4.8 |
| Q2 | Q2_K | Stores most weights with only 2 bits, with a few layers kept higher | about 2.6 to 3.0 |

\*The real number of bits is a little higher than the name suggests because the scales take up space too, and some layers are kept at higher precision. Elizabeth's measured file sizes are more accurate than these estimates. The "K" versions are a newer method from llama.cpp (Gerganov et al.).

This means we are not just testing the same method at different bit levels. Q8 uses a simple method, while Q6, Q4, and Q2 use a more advanced method that mixes different levels of precision. We list this as a limitation.

## 5. Why we expect code and math to suffer the most

The first reason is that small mistakes add up. The model writes its answer one piece at a time, so if it is slightly off at every step, those small errors build on each other. In code, one wrong character like a missing colon breaks the whole program, while a normal written answer can usually survive a small mistake.

The second reason is that code is graded strictly. A HumanEval answer only counts as correct if it passes every single test, so even a small drop in quality can cause a big drop in the score.

The third reason is that some weights matter much more than others. Models have a few very large numbers (Dettmers et al., 2022) and some parts that are more important than the rest (Lin et al., 2024). With only 2 bits, there are not enough values to represent both the important numbers and the normal ones accurately.

The fourth reason is model size. Smaller models have less room for error, so they start losing quality sooner than very large models do (Dettmers and Zettlemoyer, 2023).

Overall, earlier research has found that 8 bits is almost as good as the original, around 4 bits loses a little quality, and 3 bits or lower gets much worse. Our results show whether Qwen2.5-3B follows this same pattern when writing code.

## 6. Connection to the course

Quantization changes how the model's numbers are stored without changing how the model is built or trained. This makes it a clean way to test how precision affects what a model produces. It also connects to how we evaluate models fairly, since we gave every version the same settings, and to the real limits of running models, like memory and speed.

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
