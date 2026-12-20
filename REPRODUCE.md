# Reproduce the timing experiment

The committed tables work offline without any model download. Use the following steps only to repeat the research. Run from the repository root in a disposable development environment with Git, Python, Node 24, npm, curl and zstd. Keep data outside the repository. Use Python without `-O` so the integrity checks run.

## 1. Prepare the inputs

The recorded feature run used Python 3.12.13, NumPy 2.5.5, chess 1.11.2 and ONNX Runtime 1.32.0. The reference Ponder pass used Linux CPU PyTorch 2.12.1, Python 3.14.4, NumPy 2.5.4 and ONNX Runtime 1.31.1. The steps can run on separate hosts using the same sample files. Small numerical and timing differences can occur across environments.

```sh
T=$(mktemp -d)
python3 -m venv "$T/venv"
. "$T/venv/bin/activate"
python -m pip install chess==1.11.2 numpy==2.5.5 onnxruntime==1.32.0
for m in 09 10; do
  curl -fLsS --range 0-16777215 --max-filesize 16777216 \
    "https://database.lichess.org/standard/lichess_db_standard_rated_2026-$m.pgn.zst" \
    -o "$T/$m.zst"
done
python -m research.sample "$T"
python -m research.pace "$T"
```

These are deliberately truncated 16 MiB compressed prefixes. The sampler verifies the two SHA-256 digests before decompression and drops the last partial game. If a mirror ignores range requests or the source changes, stop and check the bytes. Expected sample hashes are below.

```text
d8df26a15c2e806caa677e070e31058c2ea246f8120a92025e05a10f0a22d085  train.json
f3d103a8942a8cc6142fd9532b34b4b5e92b57ef040472b20336f0124b2547cb  test.json
```

## 2. Extract position features and fit

Use the pinned Mute encoder and its verified 79M model. Only the adapter source and its roster files are needed. No services, user database or server credentials are involved.

```sh
MUTE="$T/mute"
git init -q "$MUTE"
git -C "$MUTE" fetch --depth 1 --filter=blob:none https://github.com/Dash1971/mute-chess.git d74d4c48ec879e4a9761132ffddafa4f2b044f88
git -C "$MUTE" checkout FETCH_HEAD -- lila-adapter
ADAPTER="$MUTE/lila-adapter"
curl -fLsS https://media.githubusercontent.com/media/Dash1971/maia-chess-android/5f6743eed5491d2e8413fe0dfd1f8ef612d0aa84/assets/models/maia3-79m.onnx -o "$T/79m.onnx"
PYTHONPATH="$ADAPTER" python research/features.py "$T" "$T/79m.onnx"
PYTHONPATH="$ADAPTER" python research/features.py "$T" "$T/79m.onnx" --no-history
python -m research.fit "$T/train.jsonl"
python -m unittest discover -s tests
python -m research.benchmark
```

The feature extractor checks the worker and weights. Expect 11,518 training rows and 4,558 rows in each test variant. The reference Enhanced Lookup file has SHA-256 `62b5cdd2779b834802e2c27adcb90cdae72488a0379f97d9066bde52753df7ea`. The benchmark prints machine-specific JSON. The runtime tests also run without the experiment packages, with the research and replay tests skipped.

## 3. Compare the references

```sh
npm ci --prefix "$ADAPTER" --ignore-scripts --omit=dev --no-audit --no-fund
node research/baseline.mjs "$ADAPTER" "$T/baseline.json"
python -m research.styles "$T"
```

The following extra pass is needed only for the head-to-head Ponder comparison. Review the upstream sources before running them. On Linux, use the CPU wheels.

```sh
python -m pip install torch==2.12.1 --index-url https://download.pytorch.org/whl/cpu
for file in models model_registry; do
  curl -fLsS "https://raw.githubusercontent.com/daniel-monroe/maia3/95c0985aacb62bcaeedc30c3a9bbddfb43f91dd0/maia3/$file.py" -o "$T/$file.py"
done
curl -fLsS https://huggingface.co/UofTCSSLab/Maia3-23M-ponder/resolve/34ec2be9d651102e4ad0e9eda3d838acd69f5f9a/maia3-23m-ponder.pt -o "$T/ponder.pt"
PYTHONPATH="$ADAPTER:$T" python research/ponder.py "$T"
python -m research.score "$T"
```

The Ponder pass verifies the checkpoint hash and loads weights strictly. Analysis overwrites the CSVs in [results](results/). Compare them with the committed reference using `git diff -- results models`. Discard the temporary inputs and environment when finished.

## Sources and attribution

- [Lichess database](https://database.lichess.org/) supplies the rated standard game clocks under CC0. No raw games or identities are included here.
- [Mute Chess](https://github.com/Dash1971/mute-chess/tree/d74d4c48ec879e4a9761132ffddafa4f2b044f88/lila-adapter) supplies the v4 timing policy, style conventions and external board encoder, under AGPL-3.0-only. The encoder credits [CSSLab/maia3](https://github.com/CSSLab/maia3) for its move vocabulary and board representation.
- [Mobile Maia](https://github.com/Dash1971/maia-chess-android/tree/5f6743eed5491d2e8413fe0dfd1f8ef612d0aa84/assets/models) hosts the external Maia3 79M ONNX file used by Mute. Expected SHA-256 is `3454b03ae78baa64a87b345fdb1a457265d912caec531039b074f07eda0d8010`.
- The comparison uses [Maia3 Ponder code](https://github.com/daniel-monroe/maia3/tree/95c0985aacb62bcaeedc30c3a9bbddfb43f91dd0) ([license](research/MAIA3-LICENSE)) and [UofTCSSLab’s 23M checkpoint](https://huggingface.co/UofTCSSLab/Maia3-23M-ponder/tree/34ec2be9d651102e4ad0e9eda3d838acd69f5f9a). The table fitting step does not consume Ponder outputs. Neither neural model is redistributed or licensed by this project.
