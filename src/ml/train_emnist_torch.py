"""Retrain the Little Letters recognizer on real handwriting (EMNIST ByClass), optionally mixed
with the synthetic child-style samples, and export model.json for the app.

    pip install torch torchvision numpy
    python train_emnist_torch.py --epochs 4 --mix-synthetic train.bin
    # then: node ../build.js model.json   (or load model.json in the app's Grown-ups > Cheer sounds > Handwriting model)

Same architecture and input format as train_np.py:
  conv3x3(1->16) ReLU maxpool -> conv3x3(16->32) ReLU maxpool -> dense(1568->64) ReLU -> dense(64->62)
  28x28 input, ink = 1, cropped to the ink, longest side scaled to 20 px, centred (see raster.js).
EMNIST ByClass label order (0-9, A-Z, a-z) matches the app's class order.
"""
import argparse, base64, json
import numpy as np
import torch, torch.nn as nn, torch.nn.functional as F
from torchvision import datasets

ap = argparse.ArgumentParser()
ap.add_argument('--epochs', type=int, default=4)
ap.add_argument('--mix-synthetic', default=None, help='train.bin from gen_data.js to mix in')
ap.add_argument('--out', default='model.json')
args = ap.parse_args()

def normalise(img):
    """EMNIST image (28x28, transposed) -> app format: crop to ink, longest side 20 px, centred."""
    a = img.T.astype(np.float32) / 255.0
    ys, xs = np.where(a > 0.15)
    if len(xs) == 0: return np.zeros((28, 28), np.float32)
    a = a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    h, w = a.shape; s = 20.0 / max(h, w)
    t = torch.tensor(a)[None, None]
    nh, nw = max(1, round(h * s)), max(1, round(w * s))
    r = F.interpolate(t, size=(nh, nw), mode='bilinear', align_corners=False)[0, 0].numpy()
    out = np.zeros((28, 28), np.float32)
    y0, x0 = (28 - nh) // 2, (28 - nw) // 2
    out[y0:y0 + nh, x0:x0 + nw] = r
    return np.clip(out * 1.3, 0, 1)

def load_emnist(train):
    ds = datasets.EMNIST('data', split='byclass', train=train, download=True)
    X = np.stack([normalise(ds.data[i].numpy()) for i in range(len(ds))])
    return X, ds.targets.numpy()

print('preparing EMNIST (first run downloads ~550 MB)...')
Xtr, Ytr = load_emnist(True); Xte, Yte = load_emnist(False)
if args.mix_synthetic:
    d = np.fromfile(args.mix_synthetic, np.uint8); n = len(d) // 785
    Xs = d[:n * 784].reshape(n, 28, 28).astype(np.float32) / 255.0; Ys = d[n * 784:].astype(np.int64)
    Xtr = np.concatenate([Xtr, Xs]); Ytr = np.concatenate([Ytr, Ys])

class Net(nn.Module):
    def __init__(self):
        super().__init__()
        self.c1 = nn.Conv2d(1, 16, 3, padding=1); self.c2 = nn.Conv2d(16, 32, 3, padding=1)
        self.d1 = nn.Linear(1568, 64); self.d2 = nn.Linear(64, 62)
    def forward(self, x):
        x = F.max_pool2d(F.relu(self.c1(x)), 2); x = F.max_pool2d(F.relu(self.c2(x)), 2)
        x = x.permute(0, 2, 3, 1).flatten(1)  # HWC order, as in the app
        return self.d2(F.relu(self.d1(x)))

dev = 'cuda' if torch.cuda.is_available() else ('mps' if torch.backends.mps.is_available() else 'cpu')
net = Net().to(dev)
opt = torch.optim.Adam(net.parameters(), 2e-3)
Xt, Yt = torch.tensor(Xtr)[:, None], torch.tensor(Ytr)
for ep in range(args.epochs):
    net.train(); perm = torch.randperm(len(Xt))
    for i in range(0, len(perm), 256):
        b = perm[i:i + 256]; xb = Xt[b].to(dev); yb = Yt[b].to(dev)
        sh = np.random.randint(-2, 3, 2); xb = torch.roll(xb, (int(sh[0]), int(sh[1])), (2, 3))
        loss = F.cross_entropy(net(xb), yb); opt.zero_grad(); loss.backward(); opt.step()
    net.eval()
    with torch.no_grad():
        pr = torch.cat([net(torch.tensor(Xte[i:i + 2000])[:, None].to(dev)).argmax(1).cpu() for i in range(0, len(Xte), 2000)])
    print(f'epoch {ep + 1}: EMNIST test acc {(pr.numpy() == Yte).mean():.3f}')

sd = {k: v.detach().cpu().numpy() for k, v in net.state_dict().items()}
W = {
    'c1w': sd['c1.weight'].transpose(2, 3, 1, 0).reshape(9, 16), 'c1b': sd['c1.bias'],
    'c2w': sd['c2.weight'].transpose(2, 3, 1, 0).reshape(144, 32), 'c2b': sd['c2.bias'],
    'd1w': sd['d1.weight'].T, 'd1b': sd['d1.bias'], 'd2w': sd['d2.weight'].T, 'd2b': sd['d2.bias'],
}
out = {'classes': '0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz', 'source': 'emnist', 'tensors': {}}
for k, v in W.items():
    sc = float(np.abs(v).max() / 127) or 1.0
    q = np.clip(np.round(v / sc), -127, 127).astype(np.int8)
    out['tensors'][k] = {'shape': list(v.shape), 'scale': sc, 'data': base64.b64encode(q.tobytes()).decode()}
json.dump(out, open(args.out, 'w'))
print('wrote', args.out)
