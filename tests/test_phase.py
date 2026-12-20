import unittest
from importlib.util import find_spec
from unittest.mock import patch


@unittest.skipUnless(
    find_spec("numpy") and find_spec("chess"), "needs research packages"
)
class PhaseTests(unittest.TestCase):
    def test_phase_and_uncertainty_boundaries(self):
        import chess

        from research.phase import context

        board = chess.Board()
        self.assertEqual(context(9, board, 2.5), 0)
        self.assertEqual(context(10, board, 0.899), 1)
        self.assertEqual(context(10, board, 0.9), 2)
        self.assertEqual(context(10, board, 2.1), 3)
        # Two queens are eight material units. Adding a knight takes us over.
        board = chess.Board("3qk3/8/8/8/8/8/8/3QK3 w - - 0 30")
        self.assertEqual(context(50, board, 2.1), 6)
        board.set_piece_at(chess.B1, chess.Piece(chess.KNIGHT, chess.WHITE))
        self.assertEqual(context(50, board, 2.1), 3)

    def test_labels_before_move_and_final_unplayed_turn(self):
        import chess

        from research.phase import contexts

        moves = [
            "e2e4",
            "e7e5",
            "g1f3",
            "b8c6",
            "f1b5",
            "a7a6",
            "b5a4",
            "g8f6",
            "e1g1",
            "f8e7",
            "f1e1",
            "b7b5",
        ]
        board = chess.Board()
        turns = []
        for j, move in enumerate(moves):
            if j >= 2:
                turns.append([1.5, board.legal_moves.count()])
            board.push_uci(move)
        line = {"turns": turns, "flag": False}
        self.assertEqual(contexts({"moves": moves}, line), [0] * 10)
        line["flag"] = True
        turns.append([2.4, board.legal_moves.count()])
        self.assertEqual(contexts({"moves": moves}, line), [0] * 10 + [3])

    def test_components_and_selection(self):
        from research.phase import GRID, Variant, select

        for model in GRID:
            self.assertEqual(model.pull(0), 0)
            self.assertTrue(all(0 <= model.pull(k) <= 1 for k in range(7)))
        for k in range(1, 7):
            phase = Variant("phase", 1, 1).pull(k)
            difficulty = Variant("difficulty", 1, 1).pull(k)
            self.assertAlmostEqual(
                Variant("both", 0.75, 1).pull(k), 0.75 * phase * difficulty
            )
        picked = select(list(range(len(GRID))))
        self.assertEqual(picked["both"], Variant("both", 0.75, 1.0))
        self.assertEqual(picked["difficulty_fit"], Variant("difficulty", 0.25, 1.0))

    def test_reference_and_openings_are_identical(self):
        import numpy as np

        from research.guard_replay import Rule
        from research.phase import GRID, play
        from research.pressure import Policy, replay
        from timing import Lookup

        model = Lookup.load("models/enhanced.json")
        for base, inc, budget, floor in [
            (60, 0, 0.5, 0.4),
            (180, 2, 0.75, 0.25),
            (900, 10, 0.75, 0.25),
        ]:
            line = {
                "id": 1,
                "base": base,
                "inc": inc,
                "ratings": [1200, 1650],
                "flag": False,
                "turns": [(1.2, 20)] * 10,
            }
            reference = Policy(Rule(False, budget, 0.1, 0.5), 0.1, floor)
            expected = replay(model, line, [reference], True)
            result = play(model, line, [0] * 10, GRID, True)
            np.testing.assert_array_equal(
                result, np.broadcast_to(expected, result.shape)
            )
            line["turns"] += [(2.5, 41)] * 40
            expected = replay(model, line, [reference], True)
            actual = play(model, line, [0] * 10 + [3] * 40, GRID, True)
            np.testing.assert_array_equal(actual[0], expected[0])
            self.assertGreater(abs(actual[-1] - actual[0]).max(), 0)

    def test_mixed_pairings_against_scalar_clocks(self):
        import numpy as np

        from research.guard_replay import COST, REPEATS
        from research.phase import Variant, play
        from research.replay import SUBMIT
        from timing import SPEEDS

        line = {
            "id": 0,
            "base": 60,
            "inc": 1,
            "ratings": [1550, 1300],
            "turns": [(1, 10)] * 120,
            "flag": False,
        }
        labels = [0] * 10 + [3, 6] * 55
        variant = Variant("both", 0.75, 1.15)
        with patch(
            "research.guard_replay.sample_bands",
            return_value=np.full((4, 25 * REPEATS), 4.0),
        ):
            simulated = play(None, line, labels, [variant], True)[0]
        sides = {s: [] for s in SPEEDS.values()}
        for white in SPEEDS.values():
            for black in SPEEDS.values():
                remaining = [60.0, 60.0]
                totals = np.zeros((2, 6))
                for j in range(120):
                    i = j % 2
                    factor = (white, black)[i]
                    pull = 0.0 if j < 10 else (0.75 if i == 0 else 0.375)
                    target = 4 * ((1 - pull) * factor + pull * 1.15)
                    before = remaining[i] - 1
                    fraction = max(0, min(1, before / 6))
                    target = 1.6 + (target - 1.6) * fraction
                    wait = target - COST
                    budget = max(0, (remaining[i] - COST) * 0.5 - 0.1)
                    spent = COST + 0.5 * (wait + min(budget, wait)) + SUBMIT
                    remaining[i] -= spent
                    if remaining[i] <= 0:
                        totals[i, 3] = 1
                        totals[i, 5] = before <= 5
                        break
                    totals[i, :2] += [1, spent]
                    if remaining[i] <= 5:
                        totals[i, 2] = 1
                    remaining[i] += 1
                sides[white].append(totals[0])
                sides[black].append(totals[1])
        for row, samples in zip(simulated[1:], sides.values(), strict=True):
            np.testing.assert_allclose(row, np.mean(samples, axis=0), atol=1e-10)
