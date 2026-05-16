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
import subprocess
from pathlib import Path
import sys
import time
import threading
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from typing import Any, Dict, List

import requests

try:
    import tkinter as tk
    from tkinter import messagebox, ttk
except ImportError:  # pragma: no cover - tkinter may not be available in minimal installs
    tk = None
    ttk = None
    messagebox = None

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


class SimuladorGUI:
    def __init__(self, api_url_default: str) -> None:
        if tk is None or ttk is None or messagebox is None:
            raise RuntimeError("tkinter no esta disponible en este entorno de Python")

        self.api_url_default = api_url_default
        self.simulador = SimuladorTransacciones()
        self.cliente = ClienteAPI(api_url=api_url_default)
        self.worker_running = False
        self.backend_process: subprocess.Popen[str] | None = None
        self.backend_path = Path(__file__).with_name("backend_app.py")

        self.root = tk.Tk()
        self.root.title("Simulador de Transacciones")
        self.root.geometry("1040x760")
        self.root.minsize(920, 680)
        self.root.configure(bg="#0f172a")

        self.count_var = tk.StringVar(value="20")
        self.api_url_var = tk.StringVar(value=api_url_default)
        self.status_var = tk.StringVar(value="Listo para generar transacciones")
        self.progress_var = tk.IntVar(value=0)
        self.total_var = tk.StringVar(value="0")
        self.sent_var = tk.StringVar(value="0")
        self.failed_var = tk.StringVar(value="0")
        self.backend_status_var = tk.StringVar(value="API local: no verificada")

        self._configure_styles()
        self._build_layout()
        self.root.protocol("WM_DELETE_WINDOW", self.close)
        self.root.after(150, self.start_backend_service)

    def _configure_styles(self) -> None:
        style = ttk.Style(self.root)
        style.theme_use("clam")
        style.configure("Root.TFrame", background="#0f172a")
        style.configure("Hero.TFrame", background="#111827")
        style.configure("Card.TFrame", background="#111827", relief="flat")
        style.configure("TLabel", background="#111827", foreground="#e5e7eb", font=("Segoe UI", 10))
        style.configure("Muted.TLabel", background="#111827", foreground="#94a3b8", font=("Segoe UI", 9))
        style.configure("Title.TLabel", background="#111827", foreground="#f8fafc", font=("Segoe UI Semibold", 22))
        style.configure("Subtitle.TLabel", background="#111827", foreground="#cbd5e1", font=("Segoe UI", 10))
        style.configure("Accent.TButton", font=("Segoe UI Semibold", 10), padding=(14, 8))
        style.map(
            "Accent.TButton",
            background=[("active", "#2563eb"), ("!disabled", "#1d4ed8")],
            foreground=[("!disabled", "#ffffff")],
        )
        style.configure("Secondary.TButton", font=("Segoe UI", 10), padding=(12, 8))
        style.map(
            "Secondary.TButton",
            background=[("active", "#334155"), ("!disabled", "#1f2937")],
            foreground=[("!disabled", "#e5e7eb")],
        )
        style.configure("TEntry", padding=8)
        style.configure("TSpinbox", padding=8)
        style.configure("TSeparator", background="#1f2937")
        style.configure(
            "Dark.Horizontal.TProgressbar",
            troughcolor="#1f2937",
            background="#22c55e",
            bordercolor="#1f2937",
            lightcolor="#22c55e",
            darkcolor="#22c55e",
        )

    def _build_layout(self) -> None:
        outer = ttk.Frame(self.root, style="Root.TFrame", padding=24)
        outer.pack(fill="both", expand=True)

        hero = ttk.Frame(outer, style="Hero.TFrame", padding=24)
        hero.pack(fill="x")

        title = ttk.Label(hero, text="Simulador de Transacciones", style="Title.TLabel")
        title.pack(anchor="w")
        subtitle = ttk.Label(
            hero,
            text="Genera y envía lotes de transacciones desde una interfaz visual, sin usar la terminal.",
            style="Subtitle.TLabel",
        )
        subtitle.pack(anchor="w", pady=(6, 0))

        stats = ttk.Frame(hero, style="Hero.TFrame")
        stats.pack(fill="x", pady=(18, 0))

        for label, variable in (("Solicitadas", self.total_var), ("Enviadas", self.sent_var), ("Fallidas", self.failed_var)):
            card = tk.Frame(stats, bg="#0f172a", highlightbackground="#1f2937", highlightthickness=1)
            card.pack(side="left", expand=True, fill="both", padx=(0, 12))
            ttk.Label(card, text=label, style="Muted.TLabel").pack(anchor="w", padx=14, pady=(12, 0))
            ttk.Label(card, textvariable=variable, style="Title.TLabel").pack(anchor="w", padx=14, pady=(0, 12))

        form = ttk.Frame(outer, style="Root.TFrame")
        form.pack(fill="x", pady=(20, 16))

        left = tk.Frame(form, bg="#111827", highlightbackground="#1f2937", highlightthickness=1)
        left.pack(side="left", fill="both", expand=True, padx=(0, 12))

        ttk.Label(left, text="Parametros", style="Subtitle.TLabel").pack(anchor="w", padx=16, pady=(14, 4))

        grid = ttk.Frame(left, style="Card.TFrame")
        grid.pack(fill="x", padx=16, pady=(0, 16))

        ttk.Label(grid, text="Cantidad de transacciones").grid(row=0, column=0, sticky="w", pady=(0, 4))
        count_entry = ttk.Entry(grid, textvariable=self.count_var, width=16)
        count_entry.grid(row=1, column=0, sticky="we", padx=(0, 16), pady=(0, 12))

        ttk.Label(grid, text="URL del API").grid(row=0, column=1, sticky="w", pady=(0, 4))
        api_entry = ttk.Entry(grid, textvariable=self.api_url_var)
        api_entry.grid(row=1, column=1, sticky="we", pady=(0, 12))

        actions = ttk.Frame(grid, style="Card.TFrame")
        actions.grid(row=2, column=1, sticky="e", pady=(10, 0))

        self.run_button = ttk.Button(actions, text="Generar y enviar", style="Accent.TButton", command=self.start_batch)
        self.run_button.pack(side="left", padx=(0, 10))

        clear_button = ttk.Button(actions, text="Limpiar registro", style="Secondary.TButton", command=self.clear_log)
        clear_button.pack(side="left")

        grid.columnconfigure(0, weight=1)
        grid.columnconfigure(1, weight=2)

        right = tk.Frame(form, bg="#111827", highlightbackground="#1f2937", highlightthickness=1, width=320)
        right.pack(side="right", fill="y")
        right.pack_propagate(False)

        ttk.Label(right, text="Estado", style="Subtitle.TLabel").pack(anchor="w", padx=16, pady=(14, 4))
        ttk.Label(right, textvariable=self.status_var, style="TLabel", wraplength=280, justify="left").pack(anchor="w", padx=16)
        ttk.Label(right, textvariable=self.backend_status_var, style="Muted.TLabel", wraplength=280, justify="left").pack(anchor="w", padx=16, pady=(8, 0))

        self.progress = ttk.Progressbar(right, orient="horizontal", mode="determinate", style="Dark.Horizontal.TProgressbar")
        self.progress.pack(fill="x", padx=16, pady=(16, 10))

        hint = ttk.Label(
            right,
            text="La ejecucion se hace en segundo plano para no congelar la ventana.",
            style="Muted.TLabel",
            wraplength=280,
            justify="left",
        )
        hint.pack(anchor="w", padx=16)

        log_frame = tk.Frame(outer, bg="#111827", highlightbackground="#1f2937", highlightthickness=1)
        log_frame.pack(fill="both", expand=True)

        header = ttk.Frame(log_frame, style="Hero.TFrame")
        header.pack(fill="x", padx=16, pady=(14, 8))
        ttk.Label(header, text="Registro de ejecucion", style="Subtitle.TLabel").pack(side="left")
        ttk.Label(header, text="Cada transaccion aparece a medida que se procesa.", style="Muted.TLabel").pack(side="right")

        self.log_text = tk.Text(
            log_frame,
            bg="#0b1220",
            fg="#e5e7eb",
            insertbackground="#e5e7eb",
            relief="flat",
            wrap="word",
            font=("Consolas", 10),
            height=18,
        )
        self.log_text.pack(fill="both", expand=True, padx=16, pady=(0, 16))
        self.log_text.configure(state="disabled")

        self._log_line("Listo. Define la cantidad y presiona 'Generar y enviar'.")
        self.root.after(200, self.refresh_backend_status)

    def _log_line(self, message: str) -> None:
        self.log_text.configure(state="normal")
        self.log_text.insert("end", f"{message}\n")
        self.log_text.see("end")
        self.log_text.configure(state="disabled")

    def clear_log(self) -> None:
        if self.worker_running:
            return
        self.log_text.configure(state="normal")
        self.log_text.delete("1.0", "end")
        self.log_text.configure(state="disabled")
        self._log_line("Registro limpio.")

    def _set_running(self, running: bool) -> None:
        self.worker_running = running
        state = "disabled" if running else "normal"
        self.run_button.configure(state=state)

    def _backend_api_url(self) -> str:
        return self.api_url_var.get().strip()

    def check_backend_available(self) -> bool:
        api_url = self._backend_api_url()
        if not api_url:
            return False
        try:
            response = requests.get(api_url, timeout=2)
            return response.ok
        except requests.RequestException:
            return False

    def refresh_backend_status(self) -> None:
        if self.check_backend_available():
            self.backend_status_var.set("API local: disponible")
        else:
            self.backend_status_var.set("API local: no disponible")
            if not self.worker_running:
                self.root.after(1000, self.refresh_backend_status)

    def start_backend_service(self) -> None:
        if self.check_backend_available():
            self.backend_status_var.set("API local: ya estaba disponible")
            self._log_line("La API ya estaba corriendo.")
            return

        if not self.backend_path.exists():
            messagebox.showerror("No se puede iniciar la API", f"No se encontro {self.backend_path.name}")
            return

        try:
            self.backend_process = subprocess.Popen([sys.executable, str(self.backend_path), "--port", "5001"])
        except OSError as exc:
            messagebox.showerror("No se puede iniciar la API", str(exc))
            return

        self.backend_status_var.set("API local: iniciando...")
        self._log_line("Iniciando backend local en el puerto 5001...")
        self.root.after(1500, self.refresh_backend_status)

    def stop_backend_service(self) -> None:
        process = self.backend_process
        self.backend_process = None

        if process is None:
            return

        if process.poll() is not None:
            return

        try:
            process.terminate()
            process.wait(timeout=3)
        except Exception:
            try:
                if process.poll() is None:
                    subprocess.run(
                        ["taskkill", "/F", "/T", "/PID", str(process.pid)],
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,
                        check=False,
                    )
            except Exception:
                pass
            try:
                process.kill()
            except Exception:
                pass

    def ensure_backend_service(self) -> bool:
        if self.check_backend_available():
            return True

        self._log_line("La API no responde. Intentando iniciarla automaticamente...")
        self.start_backend_service()

        for _ in range(10):
            self.root.update_idletasks()
            self.root.update()
            if self.check_backend_available():
                return True
            time.sleep(0.2)

        return False

    def _parse_count(self) -> int:
        raw_count = self.count_var.get().strip()
        try:
            value = int(raw_count)
        except ValueError as exc:
            raise ValueError("La cantidad debe ser un entero mayor a 0") from exc
        if value <= 0:
            raise ValueError("La cantidad debe ser mayor a 0")
        return value

    def start_batch(self) -> None:
        if self.worker_running:
            return

        try:
            count = self._parse_count()
        except ValueError as exc:
            messagebox.showerror("Dato invalido", str(exc))
            return

        api_url = self.api_url_var.get().strip()
        if not api_url:
            messagebox.showerror("Dato invalido", "La URL del API no puede estar vacia")
            return

        if not self.ensure_backend_service():
            messagebox.showerror(
                "API no disponible",
                "No se pudo conectar al backend local en 5001. Presiona 'Iniciar API' o abre backend_app.py manualmente.",
            )
            return

        self.simulador = SimuladorTransacciones()
        self.cliente = ClienteAPI(api_url=api_url)
        self.progress.configure(maximum=count, value=0)
        self.total_var.set(str(count))
        self.sent_var.set("0")
        self.failed_var.set("0")
        self.status_var.set("Generando lote de transacciones...")
        self._set_running(True)
        self._log_line(f"Iniciando ejecucion con {count} transacciones hacia {api_url}")

        thread = threading.Thread(target=self._worker_batch, args=(count,), daemon=True)
        thread.start()

    def _worker_batch(self, count: int) -> None:
        sent = 0
        failed = 0

        for index, transaccion in enumerate(self.simulador.generar_lote(count), start=1):
            resultado = self.cliente.enviar(transaccion)
            status = int(resultado.get("status", 0) or 0)
            if 200 <= status < 300:
                sent += 1
                status_text = f"OK {status}"
            else:
                failed += 1
                error_text = resultado.get("error") or resultado.get("response") or "Error desconocido"
                status_text = f"ERROR {status}: {error_text}"

            resumen = (
                f"#{index:03d} | Monto ${transaccion['Monto_USD']:.2f} | {transaccion['Ciudad']} | "
                f"{transaccion['Tipo_Transaccion']} | {status_text}"
            )
            self.root.after(0, self._on_transaction_processed, index, count, sent, failed, resumen)

        self.root.after(0, self._finish_batch, sent, failed)

    def _on_transaction_processed(self, index: int, count: int, sent: int, failed: int, resumen: str) -> None:
        self.progress.configure(value=index)
        self.sent_var.set(str(sent))
        self.failed_var.set(str(failed))
        self.status_var.set(f"Procesando {index}/{count}")
        self._log_line(resumen)

    def _finish_batch(self, sent: int, failed: int) -> None:
        self._set_running(False)
        self.status_var.set(f"Finalizado. Exitosas: {sent} | Fallidas: {failed}")
        self._log_line(f"Lote terminado. Exitosas: {sent} | Fallidas: {failed}")

    def run(self) -> None:
        self.root.mainloop()

    def close(self) -> None:
        self.stop_backend_service()
        self.root.destroy()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Simulador de transacciones antifraude")
    parser.add_argument("--mode", choices=["batch", "stream"], default="batch", help="batch: envia N transacciones, stream: loop continuo")
    parser.add_argument("--count", type=int, default=None, help="cantidad de transacciones para modo batch")
    parser.add_argument("--api-url", type=str, default=API_URL_DEFAULT, help="endpoint REST para POST /api/transactions")
    parser.add_argument("--min-interval", type=float, default=1.0, help="segundos minimos en modo stream")
    parser.add_argument("--max-interval", type=float, default=3.0, help="segundos maximos en modo stream")
    parser.add_argument("--seed", type=int, default=None, help="semilla para reproducibilidad")
    parser.add_argument("--gui", action="store_true", help="abre una interfaz grafica para generar lotes")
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

    if args.gui or len(sys.argv) == 1:
        if tk is None:
            raise RuntimeError("tkinter no esta disponible. Usa el modo terminal con --count o instala soporte Tk.")
        gui = SimuladorGUI(api_url_default=args.api_url)
        gui.run()
        return

    simulador = SimuladorTransacciones(seed=args.seed)
    cliente = ClienteAPI(api_url=args.api_url)

    if args.mode == "batch":
        batch_count = resolve_batch_count(args.count)
        run_batch(simulador, cliente, batch_count)
    else:
        run_stream(simulador, cliente, args.min_interval, args.max_interval)


if __name__ == "__main__":
    main()
