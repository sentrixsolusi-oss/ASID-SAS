import json
import threading

import websocket

from PySide6.QtCore import QThread, Signal

from config import (
    WS_URL,
    SERVER_URL,
    DEVICE_TOKEN,
    RECONNECT_INTERVAL
)


class WebSocketClient(QThread):

    connected = Signal()
    disconnected = Signal()
    event_received = Signal(dict)
    error_received = Signal(str)

    def __init__(self):
        super().__init__()

        self.stop_event = threading.Event()
        self.ws = None

    def on_open(self, ws):
        self.connected.emit()

    def on_message(self, ws, message):

        try:
            data = json.loads(message)

            if isinstance(data, dict):
                self.event_received.emit(data)

        except Exception as error:
            self.error_received.emit(str(error))

    def on_error(self, ws, error):
        self.error_received.emit(str(error))

    def on_close(self, ws, code, message):
        # The run loop emits the authoritative disconnect event in finally.
        pass

    def run(self):

        if not DEVICE_TOKEN:
            self.error_received.emit(
                "Device Token is not configured."
            )
            return

        while not self.stop_event.is_set():

            try:

                self.ws = websocket.WebSocketApp(
                    WS_URL,
                    header=[
                        f"Authorization: Bearer {DEVICE_TOKEN}"
                    ],
                    on_open=self.on_open,
                    on_message=self.on_message,
                    on_error=self.on_error,
                    on_close=self.on_close
                )

                self.ws.run_forever(
                    origin=SERVER_URL,
                    ping_interval=30,
                    ping_timeout=10
                )

            except Exception as error:

                self.error_received.emit(
                    str(error)
                )

            finally:
                self.disconnected.emit()

            self.stop_event.wait(
                RECONNECT_INTERVAL
            )

    def stop(self):

        self.stop_event.set()

        if self.ws:
            self.ws.close()
