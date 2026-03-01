"""
Flask REST API — thin routing layer only.
No business logic here; all computation delegated to script_engine and transaction_parser.

Serves the frontend/ directory as static files so the browser uses the same origin
(http://localhost:5002) for both HTML and API calls — no CORS issues.
"""
import os
from flask import Flask, jsonify, request
from flask_cors import CORS
from . import transaction_parser, script_engine

_FRONTEND = os.path.join(os.path.dirname(__file__), '..', 'frontend')

app = Flask(__name__, static_folder=_FRONTEND, static_url_path='')
CORS(app)


@app.route('/')
def index():
    return app.send_static_file('index.html')


@app.route("/api/transactions", methods=["GET"])
def get_transactions():
    return jsonify({"transactions": transaction_parser.list_transactions()})


@app.route("/api/execute", methods=["POST"])
def execute():
    body = request.get_json(silent=True) or {}
    tx_id = body.get("tx_id", "").strip()
    if not tx_id:
        return jsonify({"error": "Missing tx_id", "detail": "POST body must include {\"tx_id\": \"...\"}"}), 400

    try:
        tx = transaction_parser.get_transaction(tx_id)
    except KeyError as exc:
        return jsonify({"error": "Unknown tx_id", "detail": str(exc)}), 404

    try:
        phases, steps = script_engine.build_trace(tx)
    except Exception as exc:
        return jsonify({"error": "Trace build failed", "detail": str(exc)}), 500

    return jsonify({
        "tx_id":      tx["id"],
        "tx_label":   tx["label"],
        "txid":       tx["txid"],
        "description": tx["description"],
        "background": tx["background"],
        "network":    tx["network"],
        "phases":     phases,
        "steps":      steps,
    })


if __name__ == "__main__":
    app.run(debug=True, port=5002)
