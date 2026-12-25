# Metagraph Lens

Offline health analyzer for Bittensor subnet metagraph snapshots — Track 2
(Tools and Infrastructure: monitoring/analytics, debugging) of the 2026
Bittensor Global Hackathon on HackQuest.

Subnet owners and validators export a metagraph snapshot; Metagraph Lens
flags, in one stdlib-only Python CLI with no keys and no network:

- emission concentration (Gini coefficient, top-10 share)
- inactive neurons still holding >1% of stake
- trust vs consensus divergence > 0.5
- validators with stake but zero dividends
- validator weight-copying: pairwise cosine similarity of weight vectors
  (default threshold 0.98)

## Run

```bash
python3 src/metagraph_lens.py examples/sample_snapshot.json
python3 src/metagraph_lens.py examples/sample_snapshot.json --json
python3 -m unittest discover -s tests -v   # 6 tests, offline
```

Python 3.10+, standard library only. Input format is documented in
`src/metagraph_lens.py`; field names follow public Bittensor metagraph
terminology (uid/hotkey/stake/incentive/emission/trust/consensus/dividends).
Demo output: `examples/demo_output.txt` (synthetic sample snapshot, netuid 99).

## Honest status

Built during the hackathon window with AI assistance. Not yet connected to a
live chain endpoint: snapshots are file inputs, so any exporter (btcli /
subtensor query script) can feed it. Roadmap: live snapshot fetcher,
multi-block trend diffing, alert webhook.
