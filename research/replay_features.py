"""Cache pre-move legal policy entropy for every clocked turn in the test games."""

import hashlib
import json
import sys
from pathlib import Path

import chess
import numpy as np
import onnxruntime as ort
from features import mute, policy


def extract(root, weights, split="test"):
    assert hashlib.sha256(weights.read_bytes()).hexdigest() == mute.EXPECTED
    games = json.loads((root / (split + ".json")).read_text())
    options = ort.SessionOptions()
    options.intra_op_num_threads = 4
    options.inter_op_num_threads = 1
    model = ort.InferenceSession(
        str(weights), options, providers=["CPUExecutionProvider"]
    )
    seen = 0
    with (root / (split + "-replay.jsonl")).open("w") as out:
        for i, g in enumerate(games):
            board = chess.Board()
            history = [mute.tokenize(board)] * 8
            tokens, indices, ratings = [], [], []
            # A time forfeit can leave one unplayed decision. Only the guard
            # experiment requests this position, for a sensitivity check.
            moves = g["moves"] + ([None] if g.get("extra_turn") else [])
            for ply, move in enumerate(moves):
                if ply >= 2:
                    pair = g["ratings"] if board.turn else g["ratings"][::-1]
                    ratings.append(pair)
                    tokens.append(np.concatenate(history, axis=1))
                    indices.append(
                        [
                            mute.MOVE_INDEX[
                                m.uci() if board.turn else mute.mirror(m.uci())
                            ]
                            for m in board.legal_moves
                        ]
                    )
                    if ply == 2 and i % 20 == 0:
                        reference = policy(
                            model,
                            {"rating": pair[0], "opponent": pair[1]},
                            board,
                            history,
                        )
                if move is None:
                    break
                board.push_uci(move)
                history = history[1:] + [mute.tokenize(board)]
            turns = []
            for start in range(0, len(tokens), 32):
                x = np.pad(
                    np.stack(tokens[start : start + 32]), ((0, 0), (0, 0), (0, 1))
                )
                a, b = np.array(ratings[start : start + 32], dtype=np.int64).T
                logits = model.run(
                    None, {"tokens": x, "self_elo": a, "opponent_elo": b}
                )[0]
                for j, row in enumerate(logits, start):
                    z = row[indices[j]].astype(float)
                    p = np.exp(z - z.max())
                    p /= p.sum()
                    if j == 0 and i % 20 == 0:
                        np.testing.assert_allclose(p, reference, atol=1e-5, rtol=1e-4)
                    h = float(-p[p > 0] @ np.log(p[p > 0]))
                    assert np.isfinite(h)
                    turns.append([h, len(p)])
            assert len(turns) == len(moves) - 2
            print(
                json.dumps(
                    {
                        "id": i,
                        "base": g["base"],
                        "inc": g["inc"],
                        "ratings": g["ratings"],
                        "turns": turns,
                    }
                ),
                file=out,
                flush=True,
            )
            seen += len(turns)
            if i % 20 == 0 or i == len(games) - 1:
                print(i + 1, seen, flush=True)


if __name__ == "__main__":
    extract(Path(sys.argv[1]), Path(sys.argv[2]), *sys.argv[3:])
