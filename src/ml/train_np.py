"""Train the Little Letters recognizer (62 classes: 0-9, A-Z, a-z) with plain NumPy.

Architecture (same as train_emnist_torch.py, so either can produce weights for the app):
  conv3x3(1->16) ReLU maxpool2 -> conv3x3(16->32) ReLU maxpool2 -> dense(1568->64) ReLU -> dense(64->62)
Input: 28x28, ink = 1.0, crop-to-ink / longest side 20 px / centred (see raster.js).
Output: model.json with int8-quantised weights (per-tensor scale), loaded by the app.
"""
import base64, json, sys, time
import numpy as np

rng = np.random.default_rng(0)

def load(p):
    d = np.fromfile(p, np.uint8); n = len(d) // 785
    return d[:n * 784].reshape(n, 28, 28, 1).astype(np.float32) / 255.0, d[n * 784:].astype(np.int64)

Xtr, Ytr = load(sys.argv[1] if len(sys.argv) > 1 else 'train.bin')
Xte, Yte = load(sys.argv[2] if len(sys.argv) > 2 else 'test.bin')
NC = 62

def he(*s, fan): return (rng.standard_normal(s) * np.sqrt(2.0 / fan)).astype(np.float32)
P = {
    'c1w': he(9, 16, fan=9), 'c1b': np.zeros(16, np.float32),
    'c2w': he(144, 32, fan=144), 'c2b': np.zeros(32, np.float32),
    'd1w': he(1568, 64, fan=1568), 'd1b': np.zeros(64, np.float32),
    'd2w': he(64, NC, fan=64), 'd2b': np.zeros(NC, np.float32),
}

def im2col(x):  # x (B,H,W,C) -> (B,H,W,9,C) with 'same' padding
    B, H, W, C = x.shape
    xp = np.pad(x, ((0, 0), (1, 1), (1, 1), (0, 0)))
    return np.stack([xp[:, i:i + H, j:j + W, :] for i in range(3) for j in range(3)], axis=3)

def col2im(dc, shape):
    B, H, W, C = shape
    dxp = np.zeros((B, H + 2, W + 2, C), np.float32)
    k = 0
    for i in range(3):
        for j in range(3):
            dxp[:, i:i + H, j:j + W, :] += dc[:, :, :, k, :]; k += 1
    return dxp[:, 1:-1, 1:-1, :]

def conv_f(x, w, b):
    B, H, W, C = x.shape
    cols = im2col(x).reshape(B * H * W, 9 * C)
    return (cols @ w + b).reshape(B, H, W, -1), cols

def pool_f(x):
    B, H, W, C = x.shape
    r = x.reshape(B, H // 2, 2, W // 2, 2, C)
    m = r.max(axis=(2, 4))
    mask = (r == m[:, :, None, :, None, :])
    return m, mask

def pool_b(d, mask):
    return (mask * d[:, :, None, :, None, :]).reshape(mask.shape[0], mask.shape[1] * 2, mask.shape[3] * 2, -1)

def forward(x, P, keep=False):
    z1, cols1 = conv_f(x, P['c1w'], P['c1b']); a1 = np.maximum(z1, 0); p1, m1 = pool_f(a1)
    z2, cols2 = conv_f(p1, P['c2w'], P['c2b']); a2 = np.maximum(z2, 0); p2, m2 = pool_f(a2)
    f = p2.reshape(len(x), -1)
    z3 = f @ P['d1w'] + P['d1b']; a3 = np.maximum(z3, 0)
    lo = a3 @ P['d2w'] + P['d2b']
    if not keep: return lo
    return lo, (x, cols1, z1, m1, p1, cols2, z2, m2, f, z3, a3)

def backward(dlo, cache, P):
    x, cols1, z1, m1, p1, cols2, z2, m2, f, z3, a3 = cache
    G = {}
    G['d2w'] = a3.T @ dlo; G['d2b'] = dlo.sum(0)
    da3 = dlo @ P['d2w'].T; dz3 = da3 * (z3 > 0)
    G['d1w'] = f.T @ dz3; G['d1b'] = dz3.sum(0)
    dp2 = (dz3 @ P['d1w'].T).reshape(len(x), 7, 7, 32)
    dz2 = pool_b(dp2, m2) * (z2 > 0)
    d2 = dz2.reshape(-1, 32)
    G['c2w'] = cols2.T @ d2; G['c2b'] = d2.sum(0)
    dp1 = col2im((d2 @ P['c2w'].T).reshape(len(x), 14, 14, 9, 16), p1.shape)
    dz1 = pool_b(dp1, m1) * (z1 > 0)
    d1 = dz1.reshape(-1, 16)
    G['c1w'] = cols1.T @ d1; G['c1b'] = d1.sum(0)
    return G

def augment(xb):
    out = np.empty_like(xb)
    for i in range(len(xb)):
        dy, dx = rng.integers(-2, 3, 2)
        out[i] = np.roll(np.roll(xb[i], dy, 0), dx, 1)
    return out

M = {k: np.zeros_like(v) for k, v in P.items()}; V = {k: np.zeros_like(v) for k, v in P.items()}
lr, b1, b2, t = 2e-3, 0.9, 0.999, 0
EPOCHS = int(sys.argv[3]) if len(sys.argv) > 3 else 6
BS = 128
for ep in range(EPOCHS):
    idx = rng.permutation(len(Xtr)); t0 = time.time(); tl = 0; n = 0
    if ep == EPOCHS - 2: lr *= 0.3
    for s in range(0, len(idx), BS):
        bi = idx[s:s + BS]; xb = augment(Xtr[bi]); yb = Ytr[bi]
        lo, cache = forward(xb, P, keep=True)
        lo = lo - lo.max(1, keepdims=True); pr = np.exp(lo); pr /= pr.sum(1, keepdims=True)
        tl += -np.log(pr[np.arange(len(yb)), yb] + 1e-9).sum(); n += len(yb)
        d = pr; d[np.arange(len(yb)), yb] -= 1; d /= len(yb)
        G = backward(d, cache, P); t += 1
        for k in P:
            g = G[k] + (1e-4 * P[k] if k.endswith('w') else 0)
            M[k] = b1 * M[k] + (1 - b1) * g; V[k] = b2 * V[k] + (1 - b2) * g * g
            P[k] -= lr * (M[k] / (1 - b1 ** t)) / (np.sqrt(V[k] / (1 - b2 ** t)) + 1e-8)
    acc = np.mean(np.concatenate([forward(Xte[i:i + 500], P).argmax(1) for i in range(0, len(Xte), 500)]) == Yte)
    print(f'epoch {ep + 1}: loss {tl / n:.3f}  test acc {acc:.3f}  ({time.time() - t0:.0f}s)', flush=True)

# Export int8 weights
out = {'arch': 'c16-c32-d64', 'classes': '0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz', 'tensors': {}}
for k, v in P.items():
    sc = float(np.abs(v).max() / 127) or 1.0
    q = np.clip(np.round(v / sc), -127, 127).astype(np.int8)
    out['tensors'][k] = {'shape': list(v.shape), 'scale': sc, 'data': base64.b64encode(q.tobytes()).decode()}
json.dump(out, open('model.json', 'w'))
# Accuracy with quantised weights
Q = {k: np.frombuffer(base64.b64decode(o['data']), np.int8).astype(np.float32).reshape(o['shape']) * o['scale'] for k, o in out['tensors'].items()}
acc = np.mean(np.concatenate([forward(Xte[i:i + 500], Q).argmax(1) for i in range(0, len(Xte), 500)]) == Yte)
np.save('sample_probe.npy', Xte[:5]); print('quantised test acc', round(float(acc), 3), 'probe labels', Yte[:5].tolist())
