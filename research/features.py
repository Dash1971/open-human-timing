"""Offline extraction. Use Mute's encoder and legal move indexing unchanged."""

import hashlib
import json
import math
import sys
from pathlib import Path

import chess
import maia_worker as mute
import numpy as np
import onnxruntime as ort

assert hashlib.sha256(Path(mute.__file__).read_bytes()).hexdigest() == (
    "f84f05b39d1441e6fb211b2d4524b9f02cae4e18cf863949489f04dd243ccda4"
)


def positions(root, split):
    games = json.loads((root / (split + ".json")).read_text())
    for game_id, g in enumerate(games):
        board = chess.Board()
        hist = [mute.tokenize(board)] * 8
        for ply, uci in enumerate(g["moves"]):
            # A PGN clock can round to zero even when a player made another move.
            if ply in g["selected"] and g["clocks"][ply - 2] > 0:
                a = g["ratings"][ply % 2]
                b = g["ratings"][1 - ply % 2]
                before = g["clocks"][ply - 2]
                info = {
                    "game": game_id,
                    "ply": ply,
                    "tc": g["tc"],
                    "base": g["base"],
                    "inc": g["inc"],
                    "left": before,
                    "rating": a,
                    "opponent": b,
                }
                if ply == g["selected"][0] and game_id % 30 == 0:
                    expected, tokens = mute.encode(g["moves"][:ply], True)
                    assert board.fen() == expected.fen()
                    assert np.array_equal(
                        tokens[0, :, :96], np.concatenate(hist, axis=1)
                    )
                yield info, board, hist, before + g["inc"] - g["clocks"][ply]
            board.push_uci(uci)
            hist = hist[1:] + [mute.tokenize(board)]


def policy(model, info, board, hist):
    inp = np.zeros((1, 64, 97), dtype=np.float32)
    inp[0, :, :96] = np.concatenate(hist, axis=1)
    logits = model.run(
        None,
        {
            "tokens": inp,
            "self_elo": np.array([info["rating"]], np.int64),
            "opponent_elo": np.array([info["opponent"]], np.int64),
        },
    )[0][0]
    legal = [
        mute.MOVE_INDEX[m.uci() if board.turn else mute.mirror(m.uci())]
        for m in board.legal_moves
    ]
    z = logits[legal].astype(float)
    p = np.exp(z - z.max())
    p /= p.sum()
    assert np.isfinite(p).all()
    return p


if __name__ == "__main__":
    root, model_path = map(Path, sys.argv[1:3])
    assert hashlib.sha256(model_path.read_bytes()).hexdigest() == mute.EXPECTED
    opts = ort.SessionOptions()
    opts.intra_op_num_threads = 2
    opts.inter_op_num_threads = 1
    opts.add_session_config_entry("session.intra_op.allow_spinning", "0")
    model = ort.InferenceSession(
        str(model_path), opts, providers=["CPUExecutionProvider"]
    )
    no_history = sys.argv[3:] == ["--no-history"]
    for split in ("test",) if no_history else ("train", "test"):
        filename = "repeated.jsonl" if no_history else split + ".jsonl"
        with (root / filename).open("w") as f:
            for n, (info, board, hist, seconds) in enumerate(positions(root, split), 1):
                p = policy(model, info, board, [hist[-1]] * 8 if no_history else hist)
                row = dict(
                    **info,
                    seconds=seconds,
                    top=float(max(p)),
                    legal=len(p),
                    entropy=-sum(x * math.log(x) for x in p if x > 0),
                    check=board.is_check(),
                    pieces=len(board.piece_map()),
                )
                print(json.dumps(row), file=f)
                if n % 1000 == 0:
                    print(split, n, flush=True)
