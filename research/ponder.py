"""Optional external reference. Never used to fit the lookup."""

import hashlib
import json
import sys
from pathlib import Path
from types import SimpleNamespace

import torch
from features import positions
from model_registry import resolve_model_spec

from models import MAIA3Model


def evaluate(root):
    checkpoint = root / "ponder.pt"
    assert hashlib.sha256(checkpoint.read_bytes()).hexdigest() == (
        "0ac9fb74256f9be7d74808404364b90130c4d193f999c45b01e9b5ef64281bd1"
    )
    torch.set_num_threads(2)
    model = MAIA3Model(
        SimpleNamespace(**resolve_model_spec("23m-ponder").config)
    ).eval()
    weights = torch.load(checkpoint, map_location="cpu", weights_only=True)
    model.load_state_dict({k.replace("smolgen", "gab"): v for k, v in weights.items()})
    logits = []
    model.fc_ponder.register_forward_hook(lambda layer, args, out: logits.append(out))
    with torch.inference_mode(), (root / "ponder.jsonl").open("w") as f:
        print(json.dumps(model.ponder_bucket_centers.tolist()), file=f)
        for n, (info, _, history, _) in enumerate(positions(root, "test"), 1):
            clocks = torch.tensor([info["base"], info["inc"], info["left"], 0.0]) / 100
            x = torch.cat(
                [*(torch.from_numpy(h) for h in history), clocks.expand(64, 4)], 1
            )
            _, _, mean = model(
                x[None],
                torch.tensor([info["rating"]]),
                torch.tensor([info["opponent"]]),
            )
            prob = logits.pop().softmax(-1)[0]
            assert torch.allclose(mean, prob @ model.ponder_bucket_centers)
            print(json.dumps([info["game"], info["ply"], prob.tolist()]), file=f)
            if n % 500 == 0:
                print(n, flush=True)


if __name__ == "__main__":
    evaluate(Path(sys.argv[1]))
