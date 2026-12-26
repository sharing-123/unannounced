# The coin and the ledger

An agency can afford to sample the air on a fraction $r$ of days. A schedule is a sequence $X_t\in\{0,1\}$ with long run mean $r$ samples per day. The published calendar takes $X_t=1$ every sixth day. It is accurate, and it tells everyone which five days are free.

Write $\mathcal F_{t-1}$ for the full record of past sampling days. We ask that no record, however complete, ever makes a day safe.

$$P(X_t=1\mid\mathcal F_{t-1})\ \ge\ m \qquad\text{for every day } t. \tag{1}$$

The number $m$ is the floor. The calendar has $m=0$ and an independent daily coin has $m=r$. The question is what a floor costs in accuracy, and which schedule pays least.

| Symbol | Meaning | Unit |
|---|---|---|
| $r$ | sampling rate, 1/6 in the calendar | samples per day |
| $m$ | floor on the chance that a day is sampled | none |
| $P_t$ | pollution on day $t$, stationary, variance $\sigma^2$, correlation $\rho(k)$ | ug/m3 |
| $a_t$ | balance, samples taken minus samples owed | samples |
| $\varphi$ | one day persistence of pollution | none |
| $\delta$ | cut made by a polluter on a day known to be sampled | ug/m3 |

The schedule is assumed independent of the pollution it would have seen without strategic behaviour. Strategic behaviour enters separately in section 5.

## 1. Sampling error is a balance

Let $x_t=X_t-r$. Over $T$ days with $n\approx rT$ samples, the sampled mean minus the true mean is $\frac1n\sum_t x_tP_t$ to leading order. Take first a pollutant with $\rho(k)=\varphi^k$ and define the leaky balance $a_{t+1}=\varphi\,(a_t+x_t)$.

**Theorem 1.** For any stationary schedule independent of $P$, the variance of $\sum_t x_tP_t$ grows per day at the rate

$$v=\sigma^2\left(\varphi^{-2}-1\right)E[a_t^2]. \tag{2}$$

*Proof.* The rate is $\sigma^2\{E[x_t^2]+2\sum_{k\ge1}\varphi^kE[x_{t-k}x_t]\}$. Since $a_t=\sum_{k\ge1}\varphi^kx_{t-k}$, this is $\sigma^2E[x_t^2+2x_ta_t]=\sigma^2E[(a_t+x_t)^2-a_t^2]$. The first square equals $a_{t+1}^2/\varphi^2$, and stationarity gives $E[a_{t+1}^2]=E[a_t^2]$. $\square$

A pollutant whose correlation is a mixture $\sum_jw_j\varphi_j^k$ gives the same mixture of terms. As $\varphi\to1$ with $\sigma^2(1-\varphi^2)=s^2$ held fixed, pollution becomes a random walk with daily steps of variance $s^2$, the balance stops leaking, and $v\to s^2\operatorname{Var}(a)$. For a slowly varying pollutant, the statistical error of a schedule is the wobble of its sample count around the count it owes.

## 2. The ledger is optimal when pollution is persistent

**The ledger.** Each morning flip a coin that lands with chance $m$. Sample if it lands. If it does not, sample only when the balance $N_t-rt$ is at or below zero.

With $r=1/q$ this has a plain reading. The old calendar day becomes a deadline. A coin may sample early, and an early sample pays for the next deadline.

**Theorem 2.** Let $r=1/q$. Among all schedules satisfying (1), with any dependence on the past, the ledger minimises the long run variance of the balance.

*Proof.* Fix a constant $c$ and minimise the average of $(N_t-rt-c)^2$. The state is the day and the integer $N_{t}$. Work backwards from a finite horizon. Let $V$ be the value after today's decision, including today's cost, as a function of the integer count, and suppose it is convex. The value before the decision is $mV(n+1)+(1-m)\min\{V(n),V(n+1)\}$. The minimum is the infimal convolution of an integer convex function with the interval $\{0,1\}$, which is integer convex, so the sum is convex, and adding the convex cost of the previous day preserves this. Convexity makes $V(n+1)-V(n)$ nondecreasing, so skipping the sample is optimal exactly when $n$ exceeds a boundary $b_t$. The cost is coercive in the count and the problem repeats every $q$ days with the count shifted by one, so a long run optimal policy exists with $b_{t+q}=b_t+1$. The count never falls, so only the running maximum of $b_t$ matters. That maximum is nondecreasing and gains exactly one in each $q$ days, hence it jumps once per cycle, and a boundary that jumps once per cycle is a ledger started on some day of the cycle. All starting days have the same variance. Finally $\operatorname{Var}(a)=\min_cE(a-c)^2$. $\square$

`tests/test_core.py` solves the control problem by value iteration and compares it with the exact stationary law of the ledger for $q\in\{2,3,6,12\}$ and four floors. The two agree to five decimals in all sixteen cases.

**Corollary.** Under the ledger the balance never drops below $-r$ after a skipped day, and the chance of a surplus of $s$ samples decays like $e^{-\theta s}$, where $\theta>0$ solves $(1-m+me^{\theta})e^{-r\theta}=1$. At $r=1/6$ and $m=1/12$, $\theta=1.46$. An independent coin has a count whose variance grows without limit. The ledger keeps the count within a few samples forever, whatever floor below $r$ is chosen.

## 3. The best schedule that only remembers the last visit

Some field offices will not keep a running count. Suppose the chance of sampling may depend only on the days since the last sample.

**Theorem 3.** Among such schedules with rate $r$ and floor $m$, flipping the coin until a cap of $K$ days and then sampling for certain minimises the asymptotic variance of the sampled mean for every convex correlation function $\rho$. The cap follows from $\sum_{k<K}(1-m)^k+p(1-m)^K=1/r$, where $p$ is the chance of allowing one more day.

*Proof.* Let $T$ be the gap, with survival $S(k)=P(T>k)$. The rate fixes $\sum_kS(k)=1/r$ and the floor gives $S(k)\le(1-m)^k$. The capped coin has survival $S^*$ equal to the upper limit until the total is spent. Hence $\sum_{k<n}S^*(k)\ge\sum_{k<n}S(k)$ for all $n$, and with equal totals $\sum_{k\ge n}S^*(k)\le\sum_{k\ge n}S(k)$. This is the stop loss order, and with equal means it is the convex order, $T^*\le_{cx}T$. Convex order survives sums of independent gaps, so $E\rho(T_1^*+\dots+T_j^*)\le E\rho(T_1+\dots+T_j)$ for convex $\rho$. The variance of the sampled mean is $\frac{\sigma^2}{n}\{1+2\sum_jE\rho(T_1+\dots+T_j)\}$ to leading order. $\square$

For $\rho(k)=\varphi^k$ the braces reduce to a closed form with $G=E[\varphi^{T^*}]$.

$$1+2\sum_{j\ge1}G^j=\frac{1+G}{1-G}. \tag{3}$$

Varas, Marinovic and Skrzypacz (2020) found the same shape, a constant hazard followed by a review, for a principal who learns about a hidden state. Theorem 3 reaches it from sampling error, and Theorem 2 shows that a longer memory does better.

## 4. What an adversary can do

**Theorem 4.** Under (1), a polluter who knows the rule, the whole record and any forecast built from it is unseen on $V$ dirty days with probability at most $(1-m)^V$. If a dirty day gains $g$ and a sampled dirty day costs $F$, no dirty day is worth it when $g<mF$.

*Proof.* Condition on the record on each dirty day in turn and multiply. $\square$

Under the calendar the first probability is 1 for any $V$ and no fine deters.

## 5. When a leak still hurts

The floor protects against dirty days that go unseen. It does not stop a polluter who knows the ledger from cleaning up on a day that is certain to be sampled. The share of such days is $c=(r-m)/(1-m)$, and if emissions fall by $\delta$ on them the sampled mean understates the true mean by

$$\beta(m)=\delta\,c\left(\frac1r-1\right). \tag{4}$$

The calendar is the case $m=0$ and gives $\beta=\delta(1-r)$. At half floor the leak is $6/11$ of that. If the log is sealed until the end of the year, a day carries chance $r$ to anyone outside and the bias is zero.

Pooling $S$ site-years averages the noise and leaves the bias. With $M(m)$ the squared error of one site-year, the floor to choose minimises

$$\frac{M(m)}{S}+\beta(m)^2, \tag{5}$$

and the ledger is more accurate than the calendar once

$$S>\frac{M(m)-M(0)}{\beta(0)^2-\beta(m)^2}. \tag{6}$$

## 6. Where the argument stops

Theorem 2 is exact in the persistent limit. Daily pollution also has a fast component, for which every schedule with the same number of samples is about equally good, so the gap between the ledger and the capped coin is smaller in data than in the limit. The variance formulas are asymptotic in the number of samples, and one year at one in six has about sixty. Section 5 takes a polluter's response as a fixed cut. A polluter who adapts the size of the cut is outside the model.
