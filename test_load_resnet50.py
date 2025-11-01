# test_load_resnet50.py
import torch, os, json
from torchvision import models as torch_models

MODEL = "models/best_state_dict.pth"
LABELS = "models/labels.json"  # adjust if your labels.json is elsewhere

print("PWD:", os.getcwd())
print("Model exists:", os.path.exists(MODEL))
print("Labels exists:", os.path.exists(LABELS))

ckpt = torch.load(MODEL, map_location="cpu")
print("Checkpoint type:", type(ckpt))

# unwrap
sd = None
if isinstance(ckpt, dict):
    for key in ("model_state","state_dict","model","net","model_state_dict"):
        if key in ckpt:
            sd = ckpt[key]; print("Used wrapper key:", key); break
    if sd is None:
        sd = ckpt
else:
    sd = ckpt

# strip module prefix
sd = { (k[7:] if k.startswith("module.") else k): v for k,v in sd.items() }

# show sample keys
keys = list(sd.keys())
print("Total state_dict keys:", len(keys))
print("First 20 keys:", keys[:20])

# find fc & conv1
fc_key = next((k for k in keys if k.endswith(".fc.weight") or k.endswith(".classifier.weight")), None)
conv1_key = next((k for k in keys if k.endswith("conv1.weight")), None)
print("fc_key:", fc_key)
print("conv1_key:", conv1_key)
if fc_key:
    print("fc shape:", list(sd[fc_key].shape))
if conv1_key:
    print("conv1 shape:", list(sd[conv1_key].shape))

# Try building resnet50 and loading with strict=False
fc_in = sd[fc_key].shape[1] if fc_key else None
fc_out = sd[fc_key].shape[0] if fc_key else None
print("fc_in, fc_out:", fc_in, fc_out)

if fc_in == 2048:
    print("Building resnet50")
    try:
        m = torch_models.resnet50(weights=None)
    except TypeError:
        m = torch_models.resnet50(pretrained=False)
    m.fc = torch.nn.Linear(2048, int(fc_out))
else:
    print("Building resnet18 fallback")
    try:
        m = torch_models.resnet18(weights=None)
    except TypeError:
        m = torch_models.resnet18(pretrained=False)
    m.fc = torch.nn.Linear(m.fc.in_features, int(fc_out) if fc_out else m.fc.in_features)

missing, unexpected = m.load_state_dict(sd, strict=False)
print("missing count:", len(missing))
print("unexpected count:", len(unexpected))
print("missing sample:", missing[:10])
print("unexpected sample:", unexpected[:10])

# forward test
m.eval()
try:
    dummy = torch.randn(1, 3, 224, 224)
    out = m(dummy)
    print("forward OK, out shape:", out.shape)
except Exception as e:
    print("forward failed:", e)
