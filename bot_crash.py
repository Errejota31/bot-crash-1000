import time
import requests
import json
import websocket

# Credenciales de Telegram y Deriv
TELEGRAM_TOKEN = "8913633699:AAECshOXEEAUk0LdABTlnfkbZKwlGA9BrL0"
CHAT_ID = "7233651343"
DERIV_TOKEN = "pat_ee62709bd69afb94af148976bcb6cf7c2a4f4ade354d3305da61ee4a29cff287"

# Configuración del par y temporalidad
SYMBOL = "R_1000"       # Crash 1000
GRANULARITY = 60        # 60 segundos = Velas M1
VELAS_OBJETIVO = 5      # Alerta al detectar 5 velas alcistas consecutivas en M1

# Control para no duplicar alertas en la misma vela
ultimo_alerta_epoch = 0

def enviar_telegram(mensaje):
    """Envía un mensaje formateado a tu chat privado de Telegram"""
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    payload = {
        "chat_id": CHAT_ID,
        "text": mensaje,
        "parse_mode": "HTML"
    }
    try:
        requests.post(url, json=payload, timeout=10)
    except Exception as e:
        print(f"Error al enviar mensaje a Telegram: {e}")

def evaluar_velas(velas):
    """Evalúa las velas completadas para detectar el patrón de retroceso M1"""
    global ultimo_alerta_epoch
    
    # Necesitamos al menos el número de velas objetivo para analizar
    if len(velas) < VELAS_OBJETIVO + 1:
        return

    # Tomamos las últimas velas ya cerradas (excluyendo la vela actual en formación)
    velas_cerradas = velas[-(VELAS_OBJETIVO + 1):-1]
    
    # Contar cuántas velas consecutivas son alcistas (Cierre > Apertura)
    alcistas_consecutivas = 0
    for v in reversed(velas_cerradas):
        cierre = float(v.get("close", 0))
        apertura = float(v.get("open", 0))
        if cierre > apertura:
            alcistas_consecutivas += 1
        else:
            break

    ultima_vela_epoch = velas_cerradas[-1].get("epoch", 0)
    
    # Imprimir estado en la consola
    precio_actual = velas[-1].get("close")
    print(f"Vela actual | Precio: {precio_actual} | Velas alcistas M1 seguidas: {alcistas_consecutivas}/{VELAS_OBJETIVO}")

    # Disparar alerta si se alcanza el objetivo de velas y no se ha alertado en este ciclo
    if alcistas_consecutivas >= VELAS_OBJETIVO and ultima_vela_epoch != ultimo_alerta_epoch:
        ultimo_alerta_epoch = ultima_vela_epoch
        precio_entrada = velas_cerradas[-1].get("close")
        
        mensaje = (
            f"🎯 <b>¡ALERTA TRIPLE BOSS (1M)!</b>\n\n"
            f"📈 <b>Activo:</b> Crash 1000\n"
            f"📊 <b>Patrón:</b> {alcistas_consecutivas} velas alcistas seguidas en M1\n"
            f"💲 <b>Precio actual:</b> {precio_entrada}\n\n"
            f"⚠️ <i>Verifica tu zona del 50% en H1/15M antes de entrar.</i>"
        )
        enviar_telegram(mensaje)
        print(">>> ¡ALERTA ENVIADA A TELEGRAM! <<<")

def on_message(ws, message):
    data = json.loads(message)

    # Confirmación de autorización
    if "authorize" in data:
        if "error" in data:
            print("Error autorizando Token de Deriv:", data["error"]["message"])
        else:
            print("¡Autorizado con éxito en Deriv!")
            # Solicitar historial y suscripción en vivo a velas M1
            req_candles = {
                "ticks_history": SYMBOL,
                "adjust_start_time": 1,
                "count": 15,
                "end": "latest",
                "start": 1,
                "style": "candles",
                "granularity": GRANULARITY,
                "subscribe": 1
            }
            ws.send(json.dumps(req_candles))

    # Procesar recepción de datos de velas
    elif "candles" in data:
        evaluar_velas(data["candles"])

    # Procesar actualización de vela en tiempo real (OHLC)
    elif "ohlc" in data:
        # Re-solicitar historial para mantener datos actualizados
        req_update = {
            "ticks_history": SYMBOL,
            "adjust_start_time": 1,
            "count": 15,
            "end": "latest",
            "start": 1,
            "style": "candles",
            "granularity": GRANULARITY
        }
        ws.send(json.dumps(req_update))

def on_open(ws):
    print("Conectado a Deriv. Autenticando...")
    ws.send(json.dumps({"authorize": DERIV_TOKEN}))

def on_error(ws, error):
    print(f"Error de conexión: {error}")

def on_close(ws, close_status_code, close_msg):
    print("Conexión cerrada. Reconectando en 5 segundos...")
    time.sleep(5)

if __name__ == "__main__":
    print("Iniciando Bot Triple Boss Crash 1000...")
    enviar_telegram("🚀 <b>Bot Triple Boss Activo</b>\nMonitoreando patrones de retroceso en Crash 1000 M1.")
    
    ws_url = "wss://ws.derivws.com/websockets/v3?app_id=1089"
    while True:
        try:
            ws = websocket.WebSocketApp(
                ws_url,
                on_open=on_open,
                on_message=on_message,
                on_error=on_error,
                on_close=on_close
            )
            ws.run_forever()
        except Exception as e:
            print(f"Error general: {e}")
            time.sleep(5)
