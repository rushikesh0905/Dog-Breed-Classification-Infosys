# inspect_ckpt.py
import torch, json, os, sys

MODEL = "models/best_state_dict.pth"
if not os.path.exists(MODEL):
    print("ERROR: model file not found at", MODEL); sys.exit(1)

ckpt = torch.load(MODEL, map_location="cpu")
print("Loaded checkpoint type:", type(ckpt))

# unwrap candidates
state = None
if isinstance(ckpt, dict):
    for key in ("state_dict","model_state","model","net","model_state_dict"):
        if key in ckpt:
            state = ckpt[key]
            print("Using wrapper key:", key)
            break

if state is None:
    # maybe the whole dict is a state_dict
    sample_keys = list(ckpt.keys())[:20] if isinstance(ckpt, dict) else []
    print("Sample keys (first 20):", sample_keys)
    # decide
    if isinstance(ckpt, dict) and any("." in k for k in sample_keys):
        state = ckpt
    else:
        # fallback - try ckpt itself
        state = ckpt

# strip module. prefix
def strip_module(d):
    return { (k[7:] if k.startswith("module.") else k): v for k,v in d.items() }

if isinstance(state, dict):
    state = strip_module(state)
    keys = list(state.keys())
    print("Total keys in state_dict:", len(keys))
    print("First 50 keys:\n", keys[:50])
    # find fc/conv1
    fc_keys = [k for k in keys if k.endswith(".fc.weight") or "fc.weight" in k or k.endswith(".classifier.weight")]
    conv1_keys = [k for k in keys if k.endswith("conv1.weight")]
    print("fc_keys:", fc_keys)
    print("conv1_keys:", conv1_keys)
    if fc_keys:
        print("fc[0] shape:", list(state[fc_keys[0]].shape))
    if conv1_keys:
        print("conv1[0] shape:", list(state[conv1_keys[0]].shape))
else:
    print("State is not a dict. Type:", type(state))
