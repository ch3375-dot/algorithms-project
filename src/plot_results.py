"""Make figures + summary numbers from results/*.csv.   python src/plot_results.py"""
import json
import math
import os
import statistics as st
from collections import defaultdict

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib import font_manager  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES, FIG = os.path.join(ROOT, "results"), os.path.join(ROOT, "figures")
os.makedirs(FIG, exist_ok=True)

for name in ("Noto Sans CJK KR", "Noto Sans CJK JP", "NanumGothic", "Malgun Gothic"):
    if any(f.name == name for f in font_manager.fontManager.ttflist):
        plt.rcParams["font.family"] = name
        break
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["figure.dpi"] = 130

import csv  # noqa: E402


def load(name):
    with open(os.path.join(RES, name)) as f:
        return list(csv.DictReader(f))


def linfit(xs, ys):
    n = len(xs)
    mx, my = sum(xs) / n, sum(ys) / n
    sxx = sum((x - mx) ** 2 for x in xs)
    sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    slope = sxy / sxx
    icpt = my - slope * mx
    ss_tot = sum((y - my) ** 2 for y in ys)
    ss_res = sum((y - (icpt + slope * x)) ** 2 for x, y in zip(xs, ys))
    return slope, icpt, 1 - ss_res / ss_tot if ss_tot else 1.0


summary = {}
COL = {"Minimax": "#d62728", "AlphaBeta-natural": "#ff7f0e", "AlphaBeta-center": "#1f77b4"}

# ---------------------------------------------------------------- A
A = load("exp_a_depth.csv")
nodes, times = defaultdict(lambda: defaultdict(list)), defaultdict(lambda: defaultdict(list))
for r in A:
    nodes[r["algorithm"]][int(r["depth"])].append(int(r["nodes"]))
    times[r["algorithm"]][int(r["depth"])].append(float(r["time_s"]))
mean_nodes = {a: {d: st.mean(v) for d, v in sorted(ds.items())} for a, ds in nodes.items()}
mean_time = {a: {d: st.mean(v) for d, v in sorted(ds.items())} for a, ds in times.items()}

fits = {}
fig, ax = plt.subplots(figsize=(6.4, 4.2))
for a, ds in mean_nodes.items():
    xs = list(ds)
    ys = [ds[d] for d in xs]
    ax.plot(xs, ys, "o-", label=a, color=COL[a])
    s, c, r2 = linfit(xs, [math.log(y) for y in ys])
    fits[a] = {"branching_factor": math.exp(s), "r2": r2}
ax.set_yscale("log")
ax.set_xlabel("탐색 깊이 d")
ax.set_ylabel("방문 노드 수 (30개 국면 평균, log)")
ax.set_title("깊이에 따른 노드 수")
ax.grid(alpha=.3, which="both")
ax.legend()
fig.tight_layout()
fig.savefig(os.path.join(FIG, "fig1_nodes_vs_depth.png"))
plt.close(fig)

fig, ax = plt.subplots(figsize=(6.4, 4.2))
for a, ds in mean_time.items():
    ax.plot(list(ds), [v * 1000 for v in ds.values()], "o-", label=a, color=COL[a])
ax.set_yscale("log")
ax.set_xlabel("탐색 깊이 d")
ax.set_ylabel("한 수 계산 시간 (ms, 평균, log)")
ax.set_title("깊이에 따른 실행 시간")
ax.grid(alpha=.3, which="both")
ax.legend()
fig.tight_layout()
fig.savefig(os.path.join(FIG, "fig2_time_vs_depth.png"))
plt.close(fig)

# pruning ratio
ds_common = [d for d in mean_nodes["Minimax"]]
ratio_nat = [mean_nodes["Minimax"][d] / mean_nodes["AlphaBeta-natural"][d] for d in ds_common]
ratio_cen = [mean_nodes["Minimax"][d] / mean_nodes["AlphaBeta-center"][d] for d in ds_common]
fig, ax = plt.subplots(figsize=(6.4, 4.0))
w = 0.38
ax.bar([d - w / 2 for d in ds_common], ratio_nat, w, label="AlphaBeta-natural", color=COL["AlphaBeta-natural"])
ax.bar([d + w / 2 for d in ds_common], ratio_cen, w, label="AlphaBeta-center", color=COL["AlphaBeta-center"])
ax.set_xlabel("탐색 깊이 d")
ax.set_ylabel("Minimax 노드 수 ÷ Alpha-Beta 노드 수")
ax.set_title("가지치기로 줄어든 노드 배수")
ax.legend()
ax.grid(alpha=.3, axis="y")
fig.tight_layout()
fig.savefig(os.path.join(FIG, "fig3_pruning_ratio.png"))
plt.close(fig)

# phase breakdown at depth 6
phase_nodes = defaultdict(lambda: defaultdict(list))
for r in A:
    if int(r["depth"]) == 6:
        phase_nodes[r["algorithm"]][r["phase"]].append(int(r["nodes"]))
summary["phase_depth6"] = {a: {p: st.mean(v) for p, v in d.items()} for a, d in phase_nodes.items()}
summary["mean_nodes"] = {a: {str(d): v for d, v in ds.items()} for a, ds in mean_nodes.items()}
summary["mean_time_ms"] = {a: {str(d): v * 1000 for d, v in ds.items()} for a, ds in mean_time.items()}
summary["fits"] = fits
summary["ratio_center"] = dict(zip(map(str, ds_common), ratio_cen))
summary["ratio_natural"] = dict(zip(map(str, ds_common), ratio_nat))
# time per node
summary["us_per_node"] = {a: st.mean(
    [float(r["time_s"]) / int(r["nodes"]) * 1e6 for r in A if r["algorithm"] == a and int(r["depth"]) >= 4])
    for a in mean_nodes}
with open(os.path.join(RES, "exp_a_check.txt")) as f:
    summary["a_check"] = f.read().strip()

# ---------------------------------------------------------------- B
B = load("exp_b_memory.csv")
fig, ax = plt.subplots(figsize=(7, 4))
labels = [r["agent"] for r in B]
vals = [float(r["peak_kib_mean"]) for r in B]
colors = ["#d62728" if l.startswith("Mini") else "#1f77b4" if l.startswith("Alpha") else "#2ca02c" for l in labels]
ax.bar(range(len(B)), vals, color=colors)
ax.set_xticks(range(len(B)))
ax.set_xticklabels(labels, rotation=35, ha="right")
ax.set_yscale("log")
ax.set_ylabel("최대 메모리 (KiB, log)")
ax.set_title("한 수 계산 중 최대 메모리 (tracemalloc)")
for i, v in enumerate(vals):
    ax.text(i, v * 1.1, f"{v:.0f}", ha="center", fontsize=8)
ax.grid(alpha=.3, axis="y")
fig.tight_layout()
fig.savefig(os.path.join(FIG, "fig4_memory.png"))
plt.close(fig)
summary["memory"] = {r["agent"]: {"peak_kib": float(r["peak_kib_mean"]), "nodes": float(r["nodes_mean"])} for r in B}

# ---------------------------------------------------------------- C
C = load("exp_c_mcts.csv")
by_n = defaultdict(list)
for r in C:
    by_n[int(r["simulations"])].append(r)
ns = sorted(by_n)
t_ms = [st.mean(float(r["time_s"]) for r in by_n[n]) * 1000 for n in ns]
opt = [st.mean(int(r["optimal"]) for r in by_n[n]) for n in ns]
tree = [st.mean(int(r["tree_nodes"]) for r in by_n[n]) for n in ns]
slope, icpt, r2 = linfit([math.log(n) for n in ns], [math.log(t) for t in t_ms])
lin_slope, lin_icpt, lin_r2 = linfit(ns, t_ms)
summary["mcts"] = {"n": ns, "time_ms": t_ms, "optimal_rate": opt, "tree_nodes": tree,
                   "loglog_slope": slope, "loglog_r2": r2,
                   "ms_per_sim": lin_slope, "lin_r2": lin_r2}
fig, ax = plt.subplots(1, 2, figsize=(9.6, 3.9))
ax[0].loglog(ns, t_ms, "o-", color="#2ca02c")
ax[0].set_xlabel("시뮬레이션 횟수 N")
ax[0].set_ylabel("한 수 계산 시간 (ms)")
ax[0].set_title(f"MCTS 실행 시간  (log-log 기울기 {slope:.2f})")
ax[0].grid(alpha=.3, which="both")
ax[1].semilogx(ns, [o * 100 for o in opt], "o-", color="#2ca02c")
ax[1].set_xlabel("시뮬레이션 횟수 N")
ax[1].set_ylabel("기준 최적수 일치율 (%)")
ax[1].set_title("MCTS 수 품질")
ax[1].set_ylim(0, 100)
ax[1].grid(alpha=.3, which="both")
fig.tight_layout()
fig.savefig(os.path.join(FIG, "fig5_mcts.png"))
plt.close(fig)

# ---------------------------------------------------------------- D
D = load("exp_d_quality.csv")
qd = defaultdict(list)
for r in D:
    qd[int(r["depth"])].append(int(r["optimal"]))
dq = {d: st.mean(v) for d, v in sorted(qd.items())}
summary["quality_depth"] = {str(d): v for d, v in dq.items()}
mean_t_depth = {d: mean_time["AlphaBeta-center"][d] * 1000 for d in dq}
fig, ax = plt.subplots(figsize=(6.6, 4.2))
ax.plot([mean_t_depth[d] for d in dq], [dq[d] * 100 for d in dq], "o-", color="#1f77b4", label="Alpha-Beta (깊이 1~7)")
for d in dq:
    ax.annotate(f"d={d}", (mean_t_depth[d], dq[d] * 100), textcoords="offset points", xytext=(4, -10), fontsize=8)
ax.plot(t_ms, [o * 100 for o in opt], "s-", color="#2ca02c", label="MCTS (N=100~30000)")
for n, t, o in zip(ns, t_ms, opt):
    ax.annotate(f"N={n}", (t, o * 100), textcoords="offset points", xytext=(4, 4), fontsize=8)
ax.set_xscale("log")
ax.set_xlabel("한 수 계산 시간 (ms, log)")
ax.set_ylabel("기준 최적수 일치율 (%)")
ax.set_title(f"계산 시간과 기준 탐색 일치율 (기준: 깊이 8 탐색)")
ax.set_ylim(0, 105)
ax.grid(alpha=.3, which="both")
ax.legend(loc="lower right")
fig.tight_layout()
fig.savefig(os.path.join(FIG, "fig6_quality_vs_time.png"))
plt.close(fig)

# ---------------------------------------------------------------- E
E = load("exp_e_tournament.csv")
names = []
for r in E:
    for k in ("a", "b"):
        if r[k] not in names:
            names.append(r[k])
names.sort(key=lambda s: (s.split()[0], int(s.split("=")[1])))
score = defaultdict(float)
games = defaultdict(int)
pair = defaultdict(lambda: [0.0, 0])
mv_ms = defaultdict(list)
for r in E:
    a, b, w = r["a"], r["b"], r["winner"]
    sa = 1.0 if w == a else 0.5 if w == "draw" else 0.0
    pair[(a, b)][0] += sa
    pair[(a, b)][1] += 1
    pair[(b, a)][0] += 1 - sa
    pair[(b, a)][1] += 1
    score[a] += sa
    score[b] += 1 - sa
    games[a] += 1
    games[b] += 1
    mv_ms[a].append(float(r["a_ms_per_move"]))
    mv_ms[b].append(float(r["b_ms_per_move"]))
n = len(names)
mat = [[float("nan")] * n for _ in range(n)]
for i, a in enumerate(names):
    for j, b in enumerate(names):
        if i != j and (a, b) in pair:
            s, g = pair[(a, b)]
            mat[i][j] = s / g * 100
fig, ax = plt.subplots(figsize=(6.6, 5.4))
im = ax.imshow(mat, cmap="RdYlGn", vmin=0, vmax=100)
ax.set_xticks(range(n))
ax.set_yticks(range(n))
ax.set_xticklabels(names, rotation=40, ha="right")
ax.set_yticklabels(names)
for i in range(n):
    for j in range(n):
        if i != j:
            label = "—" if math.isnan(mat[i][j]) else f"{mat[i][j]:.0f}"
            ax.text(j, i, label, ha="center", va="center", fontsize=9)
ax.set_title("맞대결 승점 비율 (%) (행 = 기준, 무승부 = 0.5승)")
fig.colorbar(im, ax=ax, shrink=0.8)
fig.tight_layout()
fig.savefig(os.path.join(FIG, "fig7_tournament.png"))
plt.close(fig)
pair_game_counts = {count for _, count in pair.values()}
complete_schedule = len(pair) == n * (n - 1)
summary["tournament"] = {
    # A single count describes the schedule only when every pairing played equally often.
    "games_per_pair": next(iter(pair_game_counts)) if complete_schedule and len(pair_game_counts) == 1 else None,
    "score_pct": {a: score[a] / games[a] * 100 for a in names},
    "ms_per_move": {a: st.mean(mv_ms[a]) for a in names},
    "matrix": {
        a: {b: mat[i][j] if (a, b) in pair else None for j, b in enumerate(names) if i != j}
        for i, a in enumerate(names)
    },
    "draws": sum(1 for r in E if r["winner"] == "draw"), "total_games": len(E)}

with open(os.path.join(RES, "summary.json"), "w") as f:
    json.dump(summary, f, indent=1, ensure_ascii=False)
print(json.dumps(summary, indent=1, ensure_ascii=False)[:6000])
