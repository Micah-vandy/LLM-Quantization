"""Rebuild the published speed tables and figures from the December 14 run, offline."""
import argparse
import csv
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt

root = Path(__file__).resolve().parents[2]
data = root / "results/speed"
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--output", type=Path, required=True, help="New directory for tables and figures")
out = parser.parse_args().output


def records(name):
    with (data / name).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def write(name, records):
    with (out / (name + ".csv")).open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, list(records[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(records)


def require(valid, message):
    if not valid:
        raise ValueError(message)


m = json.loads((data / "run.json").read_text(encoding="utf-8"))
prompts = (root / "data/mt_bench_first_turn.jsonl").read_bytes().replace(b"\r\n", b"\n")
require(hashlib.sha256(prompts).hexdigest() == m["benchmark_config"]["prompt_sha256"], "Prompt file changed")
questions = [json.loads(line) for line in prompts.splitlines()]
categories = {q["question_id"]: q["category"] for q in questions}
ids = sorted(categories)
names = ["FP16", "Q8", "Q6", "Q4", "Q2"]
rows = records("measurements.csv")
sessions = records("sessions.csv")
attempts = records("failed-attempts.csv")
require(not m["synthetic"] and not m["allow_cpu"], "Expected a real GPU-only run")
require(len(sessions) == 224 and all(s["gpu_resident"] == "True" and s["context"] == "2048"
        and int(s["vram_bytes"]) >= int(s["size_bytes"]) for s in sessions), "Unexpected placement")
expected = {(c, q, i) for c in names for q in ids for i in (1, 2, 3)}
observed = {(r["condition"], int(r["question_id"]), int(r["repetition"])) for r in rows}
require(len(rows) == len(expected) == 1200 and observed == expected, "Incomplete or duplicate schedule")
errors = Counter((r["request_number"], r["question_id"], r["repetition"], r["attempt"]) for r in attempts)
require(len(attempts) == 210 and all(r["condition"] == "Q2" and r["http_status"] == "500"
        and r["failure_kind"] == "token_repeat_limit" for r in attempts), "Unexpected retry data")
results = defaultdict(list)
failure = Counter()
gaps = []
for i, r in enumerate(rows, 1):
    c, q = r["condition"], int(r["question_id"])
    require(r["gpu_resident"] == "True" and categories[q] == r["category"]
            and i == int(r["request_number"]), f"Bad metadata at {i}")
    if r["status"] == "error":
        require(c == "Q2" and r["failure_kind"] == "token_repeat_limit" and r["attempt"] == "2"
                and all(errors[str(i), str(q), r["repetition"], a] == 1 for a in ("1", "2")), f"Bad retry at {i}")
        failure[q] += 1
        continue
    require(r["status"] == "ok" and r["attempt"] == "1", f"Bad status at {i}")
    tokens = int(r["output_tokens"])
    generation_ns = int(r["generation_ns"])
    rate = tokens * 1e9 / generation_ns
    require(abs(rate - float(r["tokens_per_second"])) < 1e-8, f"Throughput mismatch at {i}")
    wall = float(r["wall_seconds"])
    gaps.append(wall - int(r["total_ns"]) / 1e9)
    results[c, q].append([rate, wall, tokens, generation_ns / 1e9])

require(len(failure) == 35 and set(failure.values()) == {3}, "Unexpected Q2 failure pattern")
common = [q for q in ids if all(len(results[c, q]) == 3 for c in names)]
fixed = [q for q in common if all(x[2] == 256 for c in names for x in results[c, q])]
require((len(common), len(fixed)) == (45, 28), "Unexpected prompt subsets")
print("Mean client minus server time (s)", np.mean(gaps))
print("Shared prompts by category", Counter(categories[q] for q in common))
out.mkdir(parents=True, exist_ok=False)


def values(c, s):
    """Average the repetitions within each prompt."""
    return np.array([np.mean(results[c, q], axis=0) for q in s])


def stats(a):
    """Resample prompt-level measurements, ratios or paired differences."""
    means = np.random.default_rng(42).choice(a, (2000, len(a))).mean(axis=1)
    return (np.mean(a), *np.quantile(means, [.025, .975]))


summary=[]
for group,s,conds in [('shared',common,names),('all',ids,names[:4]),('256_tokens',fixed,names)]:
    base=values('FP16',s)[:,0]
    for c in conds:
        rate,wall,length,gen=values(c,s).T
        avg,lo,hi=stats(rate)
        rel,rl,rh=stats(rate/base)
        summary.append(dict(group=group,model=c,prompts=len(s),tokens_sec=avg,low=lo,high=hi,
            mean_ratio_to_FP16=rel,ratio_low=rl,ratio_high=rh,client_sec=wall.mean(),
            output_tokens=length.mean(),generation_sec=gen.mean(),
            cap_fraction=np.mean([x[2]==256 for q in s for x in results[c,q]])))
write("comparisons", summary)
checks = []
for c in names:
    returned = [r for r in rows if r["condition"] == c and r["status"] == "ok"]
    n = len(returned)
    checks.append(dict(model=c, scheduled=240, returned=n, failed=240-n, completion_pct=100*n/240,
                       no_adjacent_ASCII_letters=sum(r["adjacent_ascii_letters"] == "False" for r in returned)))
write("completion", checks)

for x, y, subset in [("Q4", "FP16", ids), ("Q4", "FP16", common), ("Q2", "Q4", common), ("Q2", "Q4", fixed)]:
    a, b = values(x, subset), values(y, subset)
    print(x, y, len(subset), "throughput wins", sum(a[:, 0] > b[:, 0]), "lower latency",
          sum(a[:, 1] < b[:, 1]), "latency difference (mean and 95% interval)", stats(a[:, 1] - b[:, 1]))


navy='#162F49'
muted='#516679'
teal='#00786E'
rust='#AE4726'
grey='#DAE4E9'
colors=['#63819A','#507593','#375D7D',teal,rust]
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':11,'text.color':navy,'axes.labelcolor':muted,'xtick.color':muted,'ytick.color':navy})
fig,axes=plt.subplots(1,2,figsize=(10,3.05),gridspec_kw={'width_ratios':[1.75,1]})
fig.subplots_adjust(left=.08,right=.99,top=.80,bottom=.12,wspace=.16)
for ax,title in zip(axes,['Generation speed   /   45 shared prompts','Returned   /   240 requests each']):
    ax.set_title(title,loc='left',pad=14,fontsize=12,color=navy,weight='bold')
    ax.set_ylim(4.52,-.52)
    ax.spines[:].set_visible(False)
    ax.tick_params(length=0,pad=7,labelsize=10)
    ax.set_axisbelow(True)
a,b=axes
a.set_yticks(range(5),names,weight='bold')
a.set_xlim(0,357)
a.set_xticks([0,100,200,300],['0','100','200','300 tok/s'])
a.grid(axis='x',color=grey,lw=.75)
b.set_yticks([])
b.set_xticks([])
b.set_xlim(0,390)
for i,r in enumerate(summary[:5]):
    x=r['tokens_sec']
    a.barh(i,x,color=colors[i],height=.51)
    a.errorbar(x,i,xerr=[[x-r['low']],[r['high']-x]],color=navy,elinewidth=1.35,capsize=3,fmt='none')
    a.text(r['high']+9,i,f'{x:.2f}',va='center',fontsize=10.8,weight='bold')
    n=checks[i]['returned']
    b.barh(i,240,height=.51,color=grey)
    b.barh(i,n,height=.51,color=colors[i])
    b.text(253,i,str(n)+' / 240',va='center',fontsize=10.7,weight='bold')
fig.savefig(out/'speed-and-completion.png',dpi=250)
plt.close(fig)
fig,ax=plt.subplots(figsize=(10,2.66))
fig.subplots_adjust(left=.092,right=.975,bottom=.23,top=.84)
ax.set_axisbelow(True)
ax.spines[:].set_visible(False)
ax.tick_params(length=0,pad=7,labelsize=10)
ax.set_ylim(3.5,-.5)
ax.set_xlim(-.08,2.4)
ax.set_xticks([0,.5,1,1.5,2],['0','0.5','1.0','1.5','2.0 s'])
ax.set_yticks(range(4),names[:4],weight='bold')
ax.grid(axis='x',color=grey)
ax.set_title('Mean time saved per request versus FP16   /   all 80 prompts',pad=10,loc='left',fontsize=12,color=navy,weight='bold')
for i,c in enumerate(names[:4]):
    x=values('FP16',ids)[:,1]-values(c,ids)[:,1]
    avg,lo,hi=stats(x)
    ax.barh(i,avg,color=colors[i],height=.49)
    ax.errorbar(avg,i,xerr=[[avg-lo],[hi-avg]],color=navy,elinewidth=1.4,capsize=3,fmt='none')
    ax.text(hi+.052,i,'Baseline' if not i else f'{avg:.2f} s  •  {sum(x>0)} of 80 faster',va='center',fontsize=11,weight='bold' if i==3 else 'normal')
fig.savefig(out/'latency-savings.png',dpi=250)
plt.close(fig)
