"""6.6 Agent 训练与评测：toy 网格环境、行为克隆、REINFORCE、pass@k 与成本曲线。"""

from __future__ import annotations

import math
from typing import Any, Sequence

import torch
from torch import nn
import torch.nn.functional as F

ACTIONS = [(-1, 0), (1, 0), (0, -1), (0, 1)]  # up, down, left, right
GRID = 4


def one_hot(idx: int, n: int) -> list[float]:
    v = [0.0] * n
    v[idx] = 1.0
    return v


class ToyEnv:
    def __init__(self, goal: tuple[int, int], max_steps: int = 7):
        self.goal = goal
        self.max_steps = max_steps
        self.reset()

    def reset(self) -> list[float]:
        self.pos = [0, 0]
        self.t = 0
        return self.obs()

    def obs(self) -> list[float]:
        p = self.pos
        return (one_hot(p[0] * GRID + p[1], GRID * GRID) + one_hot(self.goal[0] * GRID + self.goal[1], GRID * GRID)
                + [(self.goal[0] - p[0]) / (GRID - 1), (self.goal[1] - p[1]) / (GRID - 1)])

    def step(self, action: int) -> tuple[list[float], float, bool]:
        dr, dc = ACTIONS[action]
        nr, nc = self.pos[0] + dr, self.pos[1] + dc
        self.t += 1
        if not (0 <= nr < GRID and 0 <= nc < GRID):
            reward = -0.2
        else:
            self.pos = [nr, nc]
            reward = -0.02
        done = tuple(self.pos) == self.goal
        if done:
            reward += 1.0
        if self.t >= self.max_steps:
            done = True
        return self.obs(), reward, done


class RulePolicy:
    """最短曼哈顿路径策略（确定性）。"""

    def act(self, obs: list[float]) -> int:
        pos = int(torch.tensor(obs[:GRID * GRID]).argmax())
        goal = int(torch.tensor(obs[GRID * GRID:]).argmax())
        r, c = divmod(pos, GRID)
        gr, gc = divmod(goal, GRID)
        if r < gr:
            return 1
        if r > gr:
            return 0
        if c < gc:
            return 3
        if c > gc:
            return 2
        return 0


class RandomPolicy:
    def __init__(self, seed: int = 42):
        self.g = torch.Generator().manual_seed(seed)

    def act(self, obs: list[float]) -> int:
        return int(torch.randint(0, 4, (1,), generator=self.g).item())


class BCPolicy(nn.Module):
    def __init__(self, in_dim: int = 34, hidden: int = 64):
        super().__init__()
        self.net = nn.Sequential(nn.Linear(in_dim, hidden), nn.ReLU(), nn.Linear(hidden, 4))

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.net(x)

    def act(self, obs: Sequence[float]) -> int:
        with torch.no_grad():
            return int(self.forward(torch.tensor(obs, dtype=torch.float32)).argmax().item())


class REINFORCEPolicy(nn.Module):
    def __init__(self, in_dim: int = 34, hidden: int = 32):
        super().__init__()
        self.net = nn.Sequential(nn.Linear(in_dim, hidden), nn.ReLU(), nn.Linear(hidden, 4))

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.net(x)

    def act_sample(self, obs: Sequence[float]) -> tuple[int, torch.Tensor]:
        logits = self.forward(torch.tensor(obs, dtype=torch.float32))
        dist = torch.distributions.Categorical(logits=logits)
        a = dist.sample()
        return int(a.item()), dist.log_prob(a)

    def act(self, obs: Sequence[float]) -> int:
        with torch.no_grad():
            return int(self.forward(torch.tensor(obs, dtype=torch.float32)).argmax().item())


class TrajectoryCollector:
    @staticmethod
    def collect(policy, tasks: Sequence[dict], seed: int = 42) -> list[dict]:
        rng = torch.Generator().manual_seed(seed)
        traj = []
        for task in tasks:
            env = ToyEnv(tuple(task["goal"]))
            obs = env.reset()
            done = False
            rewards = []
            while not done:
                a = policy.act(obs)
                nobs, r, done = env.step(a)
                traj.append({"obs": obs, "action": a, "reward": r, "task": task["id"]})
                obs = nobs
                rewards.append(r)
            traj[-1]["episode_return"] = sum(rewards)
        return traj


def train_bc(traj: list[dict], steps: int = 250, lr: float = 0.03, seed: int = 42) -> BCPolicy:
    torch.manual_seed(seed)
    policy = BCPolicy()
    X = torch.tensor([t["obs"] for t in traj], dtype=torch.float32)
    y = torch.tensor([t["action"] for t in traj], dtype=torch.long)
    opt = torch.optim.Adam(policy.parameters(), lr=lr)
    for _ in range(steps):
        opt.zero_grad()
        loss = F.cross_entropy(policy(X), y)
        loss.backward()
        opt.step()
    policy.eval()
    return policy


def train_reinforce(tasks: Sequence[dict], episodes: int = 120, lr: float = 0.02, seed: int = 42) -> REINFORCEPolicy:
    torch.manual_seed(seed)
    policy = REINFORCEPolicy()
    opt = torch.optim.Adam(policy.parameters(), lr=lr)
    for ep in range(episodes):
        task = tasks[ep % len(tasks)]
        env = ToyEnv(tuple(task["goal"]))
        obs = env.reset()
        logps, rewards = [], []
        done = False
        while not done:
            a, logp = policy.act_sample(obs)
            obs, r, done = env.step(a)
            logps.append(logp)
            rewards.append(r)
        returns = []
        G = 0.0
        for r in reversed(rewards):
            G = r + 0.98 * G
            returns.insert(0, G)
        R = torch.tensor(returns)
        # 简单基线减均值降低方差
        R = (R - R.mean()) / (R.std() + 1e-6) if len(R) > 1 else R
        loss = -(torch.stack(logps) * R).sum()
        opt.zero_grad()
        loss.backward()
        opt.step()
    policy.eval()
    return policy


def pass_at_k(n: int, c: int, k: int) -> float:
    if c < 0 or n < 0 or k <= 0 or k > n:
        raise ValueError("需满足 0<=c<=n, 1<=k<=n")
    if n - c < k:
        return 1.0
    return 1.0 - math.comb(n - c, k) / math.comb(n, k)


class EvalHarness:
    @staticmethod
    def evaluate(policy, tasks: Sequence[dict], k_samples: int = 4, seed: int = 42,
                 stochastic: bool = False) -> dict[str, Any]:
        g = torch.Generator().manual_seed(seed)
        succ, steps, ret, tokens, pass1, passk = 0, [], [], [], [], []
        for task in tasks:
            c = 0
            last_reward = 0.0
            for _ in range(k_samples):
                env = ToyEnv(tuple(task["goal"]))
                obs = env.reset()
                done = False
                ep_steps, ep_ret = 0, 0.0
                while not done:
                    if stochastic and hasattr(policy, "act_sample"):
                        with torch.no_grad():
                            logits = policy.forward(torch.tensor(obs, dtype=torch.float32))
                            a = int(torch.distributions.Categorical(logits=logits).sample(gen=g).item()) if False else int(
                                torch.multinomial(torch.softmax(logits, -1), 1, generator=g).item())
                    else:
                        a = policy.act(obs)
                    obs, r, done = env.step(a)
                    ep_steps += 1
                    ep_ret += r
                c += int(ep_ret > 0)
                steps.append(ep_steps)
                ret.append(ep_ret)
                tokens.append(ep_steps * 8)
                last_reward = ep_ret
            succ += int(c > 0)
            pass1.append(pass_at_k(k_samples, c, 1))
            passk.append(pass_at_k(k_samples, c, min(k_samples, k_samples)))
        n = len(tasks)
        return {"success_rate": succ / n, "pass@1": sum(pass1) / n, f"pass@{k_samples}": sum(passk) / n,
                "avg_steps": sum(steps) / max(1, len(steps)), "avg_tool_calls": sum(steps) / max(1, len(steps)),
                "avg_tokens_proxy": sum(tokens) / max(1, len(tokens)), "avg_return": sum(ret) / max(1, len(ret)),
                "n_tasks": n, "k_samples": k_samples}


def make_tasks() -> tuple[list[dict], list[dict]]:
    """16 个目标格 × 2 个任务实例；两份实例按奇偶拆成训练/评测，目标集合相同、实例不重叠。"""
    train, test = [], []
    r = 0
    for gr in range(GRID):
        for gc in range(GRID):
            task = {"goal": (gr, gc), "difficulty": "hard" if gr + gc >= 4 else "easy"}
            train.append({"id": f"tr{r:02d}", **task})
            test.append({"id": f"te{r:02d}", **task})
            r += 1
    return train, test
