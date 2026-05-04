#!/usr/bin/env python3
"""Backend antifraude REST para recibir y exponer transacciones."""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import os
import sqlite3
from typing import Any, Dict, List

from flask import Flask, jsonify, request
from flask_cors import CORS
import requests


app = Flask(__name__, static_folder="web", static_url_path="/web")
CORS(app)

TRANSACTIONS: List[Dict[str, Any]] = []
APPWEB_API_URL = "http://127.0.0.1:5000/api/transactions"  # App web en puerto 5000
APPWEB_CLEAR_URL = os.environ.get("APPWEB_CLEAR_URL", "http://127.0.0.1:5000/api/internal/clear-dashboard")
SIMDF_INTERNAL_TOKEN = os.environ.get("SIMDF_INTERNAL_TOKEN", "simdf-internal-key")
APPWEB_DB_PATH = os.environ.get("APPWEB_DB_PATH", r"C:\Users\juane\Downloads\APPWEB\simdf\simdf.db")

REQUIRED_FIELDS = {
    "Genero",
    "Edad",
    "Ciudad",
    "Tipo_Cuenta",
    "Monto_USD",
    "Tipo_Transaccion",
    "Categoria_Comercio",
    "Balance_Cuenta_USD",
    "Dispositivo_Transaccion",
    "Tipo_Dispositivo",
    "Porcentaje_Gasto",
    "Transaccion_Grande",
    "Saldo_Restante",
    "Compra_Riesgosa",
    "Riesgo_Edad_Monto",
    "Dia_Semana",
    "Mes",
    "Hora",
    "Transaccion_Nocturna",
}


def clear_local_transactions() -> int:
    deleted = len(TRANSACTIONS)
    TRANSACTIONS.clear()
    return deleted


def clear_appweb_sqlite_data() -> Dict[str, Any]:
    if not os.path.exists(APPWEB_DB_PATH):
        return {
            "ok": False,
            "status": 0,
            "error": f"No existe la base de datos APPWEB en {APPWEB_DB_PATH}",
            "method": "sqlite",
        }

    try:
        conn = sqlite3.connect(APPWEB_DB_PATH)
        cursor = conn.cursor()
        cursor.execute("DELETE FROM consultas")
        cursor.execute("DELETE FROM api_transactions")
        conn.commit()
        conn.close()
        return {
            "ok": True,
            "status": 200,
            "error": "",
            "method": "sqlite",
        }
    except sqlite3.Error as exc:
        return {
            "ok": False,
            "status": 0,
            "error": str(exc),
            "method": "sqlite",
        }


def enrich_transaction_payload(payload: Dict[str, Any]) -> Dict[str, Any]:
    payload = payload.copy()
    monto = float(payload.get("Monto_USD", 0))
    balance = float(payload.get("Balance_Cuenta_USD", 0))
    edad = int(payload.get("Edad", 0))
    hora = int(payload.get("Hora", 0))

    payload.setdefault("Porcentaje_Gasto", round(monto / (balance + 1), 6))
    payload.setdefault("Transaccion_Grande", 1 if monto > 1000 else 0)
    payload.setdefault("Saldo_Restante", round(balance - monto, 2))
    payload.setdefault("Compra_Riesgosa", 0)
    payload.setdefault("Riesgo_Edad_Monto", round(monto / (edad + 1), 6))
    payload.setdefault("Transaccion_Nocturna", 1 if (hora >= 22 or hora <= 5) else 0)
    return payload


def compute_risk_score(transaction: Dict[str, Any]) -> int:
    score = 0

    monto = float(transaction.get("Monto_USD", 0))
    porcentaje_gasto = float(transaction.get("Porcentaje_Gasto", 0))
    transaccion_nocturna = int(transaction.get("Transaccion_Nocturna", 0))
    transaccion_grande = int(transaction.get("Transaccion_Grande", 0))

    # Reglas simples base de riesgo para MVP antifraude.
    if monto > 3000:
        score += 45
    elif monto > 1000:
        score += 25

    if porcentaje_gasto > 0.7:
        score += 30
    elif porcentaje_gasto > 0.4:
        score += 15

    if transaccion_nocturna == 1:
        score += 15

    if transaccion_grande == 1:
        score += 10

    # Riesgo extra por canal poco común.
    if transaction.get("Dispositivo_Transaccion") in {
        "Asistente de Voz",
        "Banking Chatbot",
        "Wearable Device",
        "Biometric Scanner",
    }:
        score += 10

    return min(score, 100)


def classify_risk(score: int) -> str:
    if score >= 70:
        return "fraude"
    if score >= 35:
        return "sospechosa"
    return "segura"


@app.get("/")
def index():
    return app.send_static_file("index.html")


@app.post("/api/transactions")
def create_transaction():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify({"error": "JSON invalido"}), 400

    missing_fields = [field for field in REQUIRED_FIELDS if field not in payload]
    if missing_fields:
        return jsonify({"error": "Faltan campos requeridos", "missing_fields": sorted(missing_fields)}), 400

    risk_score = compute_risk_score(payload)
    estado = classify_risk(risk_score)

    record = {
        "id": len(TRANSACTIONS) + 1,
        "received_at_utc": datetime.now(timezone.utc).isoformat(),
        **payload,
        "risk_score": risk_score,
        "estado": estado,
    }

    TRANSACTIONS.append(record)
    
    # Enviar transacción completa al app web para que la api pueda validar y usar el modelo.
    try:
        appweb_payload = enrich_transaction_payload(payload)
        appweb_payload.update(
            {
                "risk_score": risk_score,
                "estado": estado,
            }
        )
        response = requests.post(APPWEB_API_URL, json=appweb_payload, timeout=8)
        response.raise_for_status()
    except Exception as e:
        print(f"Advertencia: No se pudo enviar transacción a {APPWEB_API_URL}: {e}")
    
    return jsonify(record), 201


@app.get("/api/transactions")
def get_transactions():
    return jsonify({"count": len(TRANSACTIONS), "transactions": TRANSACTIONS})


@app.route("/api/clear-dashboard", methods=["POST", "OPTIONS"])
def clear_dashboard_data():
    if request.method == "OPTIONS":
        return ("", 204)

    deleted_count = clear_local_transactions()

    skip_remote = str(request.headers.get("X-SIMDF-SKIP-REMOTE", "")).strip().lower() in {"1", "true", "yes"}
    remote_clear = {"ok": True, "status": 0, "error": "", "skipped": skip_remote, "method": "http"}

    if not skip_remote:
        try:
            response = requests.post(
                APPWEB_CLEAR_URL,
                headers={
                    "Content-Type": "application/json",
                    "X-SIMDF-INTERNAL-TOKEN": SIMDF_INTERNAL_TOKEN,
                },
                timeout=6,
            )
            remote_clear["status"] = int(response.status_code)
            remote_clear["ok"] = response.ok
            if not response.ok:
                remote_clear["error"] = response.text[:400]
        except Exception as exc:
            remote_clear["ok"] = False
            remote_clear["error"] = str(exc)

        # Respaldo: si la limpieza remota por HTTP falla, intentar limpieza directa del SQLite de APPWEB.
        if not remote_clear["ok"]:
            sqlite_clear = clear_appweb_sqlite_data()
            if sqlite_clear["ok"]:
                remote_clear = sqlite_clear
            else:
                remote_clear["error"] = f"HTTP: {remote_clear['error']} | SQLITE: {sqlite_clear['error']}"
                remote_clear["method"] = "http+sqlite"

    return jsonify(
        {
            "mensaje": "Datos del dashboard del simulador limpiados y sincronizados",
            "deleted_transactions": deleted_count,
            "appweb_clear": remote_clear,
        }
    ), (200 if remote_clear.get("ok", True) else 502)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Backend antifraude REST")
    parser.add_argument("--host", default="0.0.0.0", help="host de escucha")
    parser.add_argument("--port", type=int, default=5000, help="puerto de escucha")
    args = parser.parse_args()

    app.run(host=args.host, port=args.port, debug=False)
