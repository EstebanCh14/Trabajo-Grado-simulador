#!/usr/bin/env python3
"""Simulador de transacciones financieras para pruebas antifraude.

Cumple con:
- Generacion de payload JSON con campos requeridos.
- Variables calculadas y de tiempo.
- Envio HTTP POST con requests.
- Modos batch y stream.
"""

from __future__ import annotations

import argparse
import json
import random
import sys
import time
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from typing import Any, Dict, List

import requests

API_URL_DEFAULT = "http://127.0.0.1:5001/api/transactions"

CIUDADES_COLOMBIA = [
    "Bogota, Colombia",
    "Medellin, Colombia",
    "Cali, Colombia",
    "Barranquilla, Colombia",
    "Cartagena, Colombia",
    "Bucaramanga, Colombia",
    "Pereira, Colombia",
    "Santa Marta, Colombia",
    "Manizales, Colombia",
    "Villavicencio, Colombia",
    "Pasto, Colombia",
    "Popayan, Colombia",
    "Tunja, Colombia",
    "Monteria, Colombia",
    "Quibdo, Colombia",
    "Mocoa, Colombia",
    "Yopal, Colombia",
    "Leticia, Colombia",
    "Inirida, Colombia",
    "San Jose del Guaviare, Colombia",
]

GENEROS = ["Masculino", "Femenino"]
TIPOS_CUENTA = ["Ahorros", "Empresarial", "Corriente"]
TIPOS_TRANSACCION = ["Transferencia", "Pago de Factura", "Débito", "Retiro", "Crédito"]
CATEGORIAS_COMERCIO = [
    "Restaurante",
    "Supermercado",
    "Entretenimiento",
    "Salud",
    "Clothing",
    "Electrónica",
]
TIPOS_DISPOSITIVO = [
    "Punto de Venta",
    "Computador",
    "Móvil",
    "Cajero Automático",
]
DISPOSITIVOS_TRANSACCION = [
    "Asistente de Voz",
    "Dispositivo POS Móvil",
    "Cajero Automático",
    "App POS Móvil",
    "Tarjeta Virtual",
    "Mobile Device",
    "Payment Gateway Device",
    "Debit/Credit Card",
    "Bank Branch",
    "Computador",
    "Self-service Banking Machine",
    "ATM Booth Kiosk",
    "Biometric Scanner",
    "Web Browser",
    "Tablet",
    "Wearable Device",
    "QR Code Scanner",
    "Smart Card",
    "POS Terminal",
    "Banking Chatbot",
]


@dataclass
class Transaccion:
    Genero: str
    Edad: int
    Ciudad: str
    Tipo_Cuenta: str
    Monto_USD: float
    Tipo_Transaccion: str
    Categoria_Comercio: str
    Balance_Cuenta_USD: float
    Dispositivo_Transaccion: str
    Tipo_Dispositivo: str
    Porcentaje_Gasto: float
    Transaccion_Grande: int
    Saldo_Restante: float
    Compra_Riesgosa: int
    Riesgo_Edad_Monto: float
    Dia_Semana: int
    Mes: int
    Hora: int
    Transaccion_Nocturna: int
    Timestamp_UTC: str

    def to_api_payload(self) -> Dict[str, Any]:
        return {
            "Genero": self.Genero,
            "Edad": self.Edad,
            "Ciudad": self.Ciudad,
            "Tipo_Cuenta": self.Tipo_Cuenta,
            "Monto_USD": self.Monto_USD,
            "Tipo_Transaccion": self.Tipo_Transaccion,
            "Categoria_Comercio": self.Categoria_Comercio,
            "Balance_Cuenta_USD": self.Balance_Cuenta_USD,
            "Dispositivo_Transaccion": self.Dispositivo_Transaccion,
            "Tipo_Dispositivo": self.Tipo_Dispositivo,
            "Porcentaje_Gasto": self.Porcentaje_Gasto,
            "Transaccion_Grande": self.Transaccion_Grande,
            "Saldo_Restante": self.Saldo_Restante,
            "Compra_Riesgosa": self.Compra_Riesgosa,
            "Riesgo_Edad_Monto": self.Riesgo_Edad_Monto,
            "Dia_Semana": self.Dia_Semana,
            "Mes": self.Mes,
            "Hora": self.Hora,
            "Transaccion_Nocturna": self.Transaccion_Nocturna,
        }


class SimuladorTransacciones:
    def __init__(self, seed: int | None = None) -> None:
        self.rng = random.Random(seed)

    def generar_transaccion(self) -> Dict:
        genero = self.rng.choice(GENEROS)
        edad = self.rng.randint(18, 80)
        ciudad = self.rng.choice(CIUDADES_COLOMBIA)
        tipo_cuenta = self.rng.choice(TIPOS_CUENTA)
        monto = round(self.rng.uniform(10, 5000), 2)
        tipo_transaccion = self.rng.choice(TIPOS_TRANSACCION)
        categoria_comercio = self.rng.choice(CATEGORIAS_COMERCIO)
        tipo_dispositivo = self.rng.choice(TIPOS_DISPOSITIVO)
        dispositivo_transaccion = self.rng.choice(DISPOSITIVOS_TRANSACCION)

        # Balance siempre mayor o igual al monto para mantener consistencia.
        balance = round(self.rng.uniform(monto, max(monto + 2000, monto * 6)), 2)

        dia_semana = self.rng.randint(1, 7)
        mes = self.rng.randint(1, 12)
        hora = self.rng.randint(0, 23)
        transaccion_nocturna = 1 if (hora >= 22 or hora <= 5) else 0

        porcentaje_gasto = round(monto / (balance + 1), 6)
        transaccion_grande = 1 if monto > 1000 else 0
        saldo_restante = round(balance - monto, 2)
        compra_riesgosa = 0
        riesgo_edad_monto = round(monto / (edad + 1), 6)

        tx = Transaccion(
            Genero=genero,
            Edad=edad,
            Ciudad=ciudad,
            Tipo_Cuenta=tipo_cuenta,
            Monto_USD=monto,
            Tipo_Transaccion=tipo_transaccion,
            Categoria_Comercio=categoria_comercio,
            Balance_Cuenta_USD=balance,
            Dispositivo_Transaccion=dispositivo_transaccion,
            Tipo_Dispositivo=tipo_dispositivo,
            Porcentaje_Gasto=porcentaje_gasto,
            Transaccion_Grande=transaccion_grande,
            Saldo_Restante=saldo_restante,
            Compra_Riesgosa=compra_riesgosa,
            Riesgo_Edad_Monto=riesgo_edad_monto,
            Dia_Semana=dia_semana,
            Mes=mes,
            Hora=hora,
            Transaccion_Nocturna=transaccion_nocturna,
            Timestamp_UTC=datetime.now(timezone.utc).isoformat(),
        )
        return tx.to_api_payload()

    def generar_lote(self, cantidad: int) -> List[Dict]:
        if cantidad <= 0:
            raise ValueError("cantidad debe ser mayor a 0")
        return [self.generar_transaccion() for _ in range(cantidad)]


class ClienteAPI:
    def __init__(self, api_url: str, timeout: int = 8) -> None:
        self.api_url = api_url
        self.timeout = timeout
        self.session = requests.Session()

    def enviar(self, transaccion: Dict) -> Dict:
        try:
            response = self.session.post(self.api_url, json=transaccion, timeout=self.timeout)
            body: object
            try:
                body = response.json()
            except ValueError:
                body = response.text
            return {
                "status": response.status_code,
                "response": body,
            }
        except requests.RequestException as exc:
            return {
                "status": 0,
                "error": f"RequestException: {exc}",
            }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Simulador de transacciones antifraude")
    parser.add_argument("--mode", choices=["batch", "stream"], default="batch", help="batch: envia N transacciones, stream: loop continuo")
    parser.add_argument("--count", type=int, default=None, help="cantidad de transacciones para modo batch")
    parser.add_argument("--api-url", type=str, default=API_URL_DEFAULT, help="endpoint REST para POST /api/transactions")
    parser.add_argument("--min-interval", type=float, default=1.0, help="segundos minimos en modo stream")
    parser.add_argument("--max-interval", type=float, default=3.0, help="segundos maximos en modo stream")
    parser.add_argument("--seed", type=int, default=None, help="semilla para reproducibilidad")
    return parser.parse_args()


def resolve_batch_count(cli_count: int | None) -> int:
    if cli_count is not None:
        if cli_count <= 0:
            raise ValueError("count debe ser mayor a 0")
        return cli_count

    if not sys.stdin.isatty():
        # Fallback para ejecuciones no interactivas.
        return 10

    while True:
        raw = input("Cuantas transacciones quieres generar? ").strip()
        try:
            value = int(raw)
        except ValueError:
            print("Ingresa un numero entero mayor a 0.")
            continue

        if value <= 0:
            print("La cantidad debe ser mayor a 0.")
            continue
        return value


def enviar_y_loggear(cliente: ClienteAPI, transaccion: Dict) -> None:
    resultado = cliente.enviar(transaccion)
    print("Transaccion enviada:")
    print(json.dumps(transaccion, ensure_ascii=False, indent=2))
    print("Respuesta del servidor:")
    print(json.dumps(resultado, ensure_ascii=False, indent=2))
    print("-" * 60)


def run_batch(simulador: SimuladorTransacciones, cliente: ClienteAPI, count: int) -> None:
    for tx in simulador.generar_lote(count):
        enviar_y_loggear(cliente, tx)


def run_stream(simulador: SimuladorTransacciones, cliente: ClienteAPI, min_interval: float, max_interval: float) -> None:
    if min_interval <= 0 or max_interval <= 0:
        raise ValueError("min-interval y max-interval deben ser mayores a 0")
    if min_interval > max_interval:
        raise ValueError("min-interval no puede ser mayor que max-interval")

    try:
        while True:
            tx = simulador.generar_transaccion()
            enviar_y_loggear(cliente, tx)
            time.sleep(simulador.rng.uniform(min_interval, max_interval))
    except KeyboardInterrupt:
        print("\nStream detenido por el usuario.")


def main() -> None:
    args = parse_args()
    simulador = SimuladorTransacciones(seed=args.seed)
    cliente = ClienteAPI(api_url=args.api_url)

    if args.mode == "batch":
        batch_count = resolve_batch_count(args.count)
        run_batch(simulador, cliente, batch_count)
    else:
        run_stream(simulador, cliente, args.min_interval, args.max_interval)


if __name__ == "__main__":
    main()
