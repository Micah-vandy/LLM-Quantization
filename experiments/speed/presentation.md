# Micah’s three-minute speed comparison

## 0:00–0:35 · The question

If a model generates twice as many tokens per second, do you get your answer in half the time? I tested five versions of Qwen2.5-3B-Instruct on the same RTX 5070 Ti using Ollama and Python. I measured two things separately. One was how quickly the model generated tokens. The other was how long Python waited for the whole response.

## 0:35–1:05 · The experiment

I used the first question from each of the 80 MT-Bench conversations. Each version saw each question three times, for 1,200 scheduled requests. I ran one request at a time, warmed up each model, rotated model order and kept the output cap at 256 tokens. Ollama reported that each version fit on the GPU.

## 1:05–1:45 · The faster model

Show [generation rate and completion](../../figures/speed/speed-and-completion.png).

For the five-way speed comparison, I kept the 45 prompts where every version returned all three responses. I averaged repetitions within a prompt first. The error bars show the variation we estimated by resampling prompts.

FP16 generated about 115 tokens per second. Q8 and Q6 raised that to 180 and 216. Q4 reached 252, more than twice the baseline. But the average wait fell by about a quarter, from 3.99 to 2.93 seconds. The client also spent time outside generation.

## 1:45–2:25 · The fastest token rate

Show [the email example](../../results/speed/README.md#what-q2-returned-on-an-email-task).

Q2 reached 283 tokens per second. That sounds appealing until you look at what came back. On a request for a short professional email, Q4 wrote an email in about two and a half seconds. Q2 spent three seconds producing a string of digits.

Q2 returned only 135 of 240 responses. The same 35 prompts hit Ollama’s repeat limit in every repetition, even after a retry. Every Q2 response that did come back reached the output cap. Counting a response tells us very little about whether it answered the question.

## 2:25–3:00 · Checking the result

Show [time saved on all 80 prompts](../../figures/speed/latency-savings.png).

I checked whether excluding those 35 prompts changed the conclusion. Among the four versions with complete coverage, Q4 finished sooner than FP16 on 79 of 80 prompts and saved about one second per request.

For speed and completion on this setup, I’d choose Q4. We still need the team’s math, coding and memory results to decide which version makes the most sense overall.
