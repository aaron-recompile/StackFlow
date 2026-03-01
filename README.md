# StackFlow

**StackFlow** is a Bitcoin Script Execution Simulator.
It is an interactive educational tool for Bitcoin script execution.
The backend computes execution traces (including Taproot hashing primitives), and the frontend visualizes each step.

## Features

- Step-by-step script execution visualization
- Multiple transaction types:
  - Taproot Key Path
  - Taproot Script Path (3 phases)
  - P2PKH
  - SegWit (P2WPKH)
  - P2SH 2-of-2 Multisig
- Full trace loaded once, then navigated client-side (`Next` / `Auto`)
- Educational logs for stack transitions and opcode behavior

## Quick Start

### Prerequisites

- Python 3.11
- pip

### Install dependencies

```bash
pip install flask flask-cors coincurve
```

### Run the app

```bash
python3.11 -m backend.api
```

Then open:

- `http://localhost:5002`

> Why port 5002? On macOS, port 5000 is often occupied by AirTunes/AirPlay services.

## Runtime Model

The Flask server serves both:

- frontend static files
- backend API

So browser and API use the same origin (`http://localhost:5002`), avoiding `file://` and CORS issues.

## API

### `GET /api/transactions`

Returns transaction menu metadata:

```json
{
  "transactions": [
    { "id": "tapscript", "label": "🌿 Taproot — Script Path", "phase_count": 3 }
  ]
}
```

### `POST /api/execute`

Request:

```json
{ "tx_id": "tapscript" }
```

Response includes:

- `tx_id`, `tx_label`, `txid`, `description`, `background`, `network`
- `phases[]`
- `steps[]`

## Project Structure

```text
StackFlow/
├── backend/
│   ├── api.py
│   ├── script_engine.py
│   ├── taproot.py
│   ├── transaction_parser.py
│   └── opcodes.py
├── frontend/
│   ├── index.html
│   ├── visualizer.js
│   └── styles.css
├── REAL_TX_DATA.md
├── TEST_RESULTS.md
└── requirements.txt
```

## Data Notes (Important)

This project currently mixes two data categories:

- educational/mock sample entries (for clear visual teaching flow)
- real on-chain testnet samples documented in `REAL_TX_DATA.md`

Use `REAL_TX_DATA.md` + `TEST_RESULTS.md` as the source of truth for real-data verification.

## Manual Smoke Test

```bash
python3.11 -c "
from backend.transaction_parser import list_transactions, get_transaction
from backend.script_engine import build_trace
for tx_meta in list_transactions():
    tx = get_transaction(tx_meta['id'])
    phases, steps = build_trace(tx)
    print(tx_meta['id'], len(steps), 'steps', steps[-1]['result'])
"
```

## Ecosystem

This project is part of the same open Bitcoin education/tooling ecosystem as `mastering-taproot` and `btcaaron`.

## Acknowledgements

This project is supported by OpenSats.

## License

- Code: MIT (see `LICENSE.md`)
- Documentation/content: CC-BY-SA 4.0 (see `LICENSE.md`)