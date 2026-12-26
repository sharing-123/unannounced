"""A recurrent network that tries to learn when the inspector comes."""
import json, sys
from pathlib import Path
import numpy as np, torch
from torch import nn

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import unannounced as u

torch.manual_seed(0)
r, m = 1 / 6, 1 / 12
MAKE = {
    "calendar": lambda n, s: u.calendar(240, 6, n, s),
    "stratified": lambda n, s: u.stratified(240, 6, n, s),
    "coin": lambda n, s: u.coin(240, r, n, s),
    "ledger": lambda n, s: u.ledger(240, r, m, n, s),
}


class Forecaster(nn.Module):
    def __init__(self, width=48):
        super().__init__()
        self.rnn = nn.GRU(1, width, batch_first=True)
        self.out = nn.Linear(width, 1)

    def forward(self, x):
        return self.out(self.rnn(x)[0])[..., 0]


def attack(make, steps=700):
    net = Forecaster(); opt = torch.optim.Adam(net.parameters(), 5e-3); loss = nn.BCEWithLogitsLoss()
    for k in range(steps):
        x = torch.tensor(make(128, 1000 + k), dtype=torch.float32)
        opt.zero_grad(); l = loss(net(x[:, :-1, None]), x[:, 1:]); l.backward()
        nn.utils.clip_grad_norm_(net.parameters(), 1.0); opt.step()
        if k == steps * 2 // 3: opt.param_groups[0]["lr"] = 1e-3
    x = make(6000, 7)
    with torch.no_grad(): p = torch.sigmoid(net(torch.tensor(x[:, :-1, None], dtype=torch.float32))).numpy()
    p, y = p[:, 60:], x[:, 61:]
    cut = np.quantile(p, 0.2); safe = p <= cut
    out = dict(seen_on_safest_fifth=float(y[safe].mean()), n=int(safe.sum()))
    # Pollute once each month on the day that looks safest after seeing the past.
    q, seen = p[:, : 30 * 5].reshape(len(p), 5, 30), y[:, : 30 * 5].reshape(len(p), 5, 30)
    lim = np.quantile(p, 0.1); first = np.where((q <= lim).any(2), (q <= lim).argmax(2), 29)
    hit = np.take_along_axis(seen, first[..., None], 2)[..., 0]
    out["caught_per_attempt"] = float(hit.mean()); out["never_caught_in_5"] = float((~hit.any(1)).mean())
    return out


if __name__ == "__main__":
    torch.set_num_threads(4)
    k = sys.argv[1]; res = attack(MAKE[k])
    print(k, res); json.dump(res, open(ROOT / "results" / f"adversary_{k}.json", "w"))
