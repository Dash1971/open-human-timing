"""Optional offline Maia continuations after the end of human clock-loss records."""

import hashlib
import json
import sys
from pathlib import Path

import chess
import numpy as np
import onnxruntime as ort
from features import mute

DEST = Path("study/bullet")


def run(weights, dest=DEST):
    assert hashlib.sha256(weights.read_bytes()).hexdigest() == mute.EXPECTED
    options = ort.SessionOptions()
    options.intra_op_num_threads = 4
    options.inter_op_num_threads = 1
    net = ort.InferenceSession(
        str(weights), options, providers=["CPUExecutionProvider"]
    )
    rng = np.random.default_rng(161803)
    games = []
    for i, line in enumerate((dest / "fresh.jsonl").read_text().splitlines()):
        g = json.loads(line)
        if g["ending"] != "outoftime":
            continue
        b = chess.Board()
        hist = [mute.tokenize(b)] * 8
        for uci in g["moves"]:
            b.push_uci(uci)
            hist = hist[1:] + [mute.tokenize(b)]
        assert not b.is_game_over()
        games.append((b, hist, g, {"index": i, "suffix": [], "turns": []}))
    for step in range(101):
        active = [
            row
            for row in games
            if not row[0].is_game_over()
            and not row[0].is_repetition(3)
            and not row[0].is_fifty_moves()
        ]
        if step % 10 == 0:
            print(step, len(active), flush=True)
        if not active:
            break
        for start in range(0, len(active), 32):
            chunk = active[start : start + 32]
            x = np.pad(
                np.stack([np.concatenate(h, axis=1) for _, h, _, _ in chunk]),
                ((0, 0), (0, 0), (0, 1)),
            )
            white, black = np.array(
                [
                    g["ratings"] if b.turn else g["ratings"][::-1]
                    for b, _, g, _ in chunk
                ],
                dtype=np.int64,
            ).T
            logits = net.run(
                None, {"tokens": x, "self_elo": white, "opponent_elo": black}
            )[0]
            for (b, hist, g, res), row in zip(chunk, logits, strict=True):
                moves = list(b.legal_moves)
                ids = [
                    mute.MOVE_INDEX[m.uci() if b.turn else mute.mirror(m.uci())]
                    for m in moves
                ]
                z = row[ids].astype(float)
                p = np.exp(z - z.max())
                p /= p.sum()
                entropy = float(-p[p > 0] @ np.log(p[p > 0]))
                if not step:
                    assert (
                        abs(g["turns"][-1][0] - entropy) < 0.001
                        and len(moves) == g["turns"][-1][1]
                    )
                else:
                    res["turns"].append([round(entropy, 5), len(moves)])
                m = moves[rng.choice(len(moves), p=p)]
                res["suffix"].append(m.uci())
                b.push(m)
                hist[:] = hist[1:] + [mute.tokenize(b)]
    with (dest / "continuations.jsonl").open("w") as f:
        for b, _, _, r in games:
            end = b.outcome()
            r["stop"] = (
                end.termination.name
                if end
                else "threefold"
                if b.is_repetition(3)
                else "fifty"
                if b.is_fifty_moves()
                else "limit"
            )
            print(json.dumps(r, separators=(",", ":")), file=f)


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
