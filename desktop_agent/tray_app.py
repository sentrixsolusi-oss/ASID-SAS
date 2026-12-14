from concurrent.futures import ThreadPoolExecutor
from time import monotonic

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QAction
from PySide6.QtWidgets import (
    QApplication,
    QMainWindow,
    QWidget,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QHBoxLayout,
    QSystemTrayIcon,
    QMenu,
    QListWidget,
    QListWidgetItem,
    QStyle
)

from config import (
    APP_NAME,
    APP_VERSION,
    ALARM_REPEAT_INTERVAL,
    MAX_ALARM_REPEATS
)

from api_client import APIClient
from websocket_client import WebSocketClient
from audio_manager import AudioManager


class SecurityAgent(QMainWindow):

    queue_received = Signal(dict)
    action_received = Signal(dict)
    sync_failed = Signal(str)
    action_failed = Signal(str)

    def __init__(self):
        super().__init__()

        self.alerts = {}
        self.connected = False
        self.syncing = False
        self.action_busy = False
        self.exiting = False

        self.revision = 0
        self.last_played = {}
        self.play_counts = {}
        self.auto_completing = set()
        self.current_alarm_id = None

        self.executor = ThreadPoolExecutor(max_workers=2)

        self.api = APIClient()
        self.audio = AudioManager()
        self.client = WebSocketClient()

        self.setWindowTitle(APP_NAME)
        self.resize(520, 650)

        self.build_ui()
        self.build_tray()
        self.connect_signals()

        # Check alarm every 500 milliseconds
        self.alarm_timer = QTimer(self)
        self.alarm_timer.timeout.connect(
            self.play_pending_alarm
        )
        self.alarm_timer.start(500)

        # Backup synchronization every 10 seconds
        self.sync_timer = QTimer(self)
        self.sync_timer.timeout.connect(
            self.sync_queue
        )
        self.sync_timer.start(10000)

        self.client.start()
        self.sync_queue()

    # =====================================
    # USER INTERFACE
    # =====================================

    def build_ui(self):

        central = QWidget()
        layout = QVBoxLayout(central)

        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(14)

        title = QLabel("ASID SECURITY ALERT SYSTEM")
        title.setObjectName("title")

        subtitle = QLabel(
            f"Security Desktop Agent | V{APP_VERSION}"
        )

        self.connection_label = QLabel("● CONNECTING")

        self.connection_label.setStyleSheet(
            "color: #f59e0b;"
        )

        # Summary counters
        counter_layout = QHBoxLayout()

        waiting_layout = QVBoxLayout()
        waiting_layout.addWidget(QLabel("WAITING"))

        self.waiting_label = QLabel("00")
        self.waiting_label.setObjectName("waiting")

        waiting_layout.addWidget(self.waiting_label)

        ack_layout = QVBoxLayout()
        ack_layout.addWidget(QLabel("ACKNOWLEDGED"))

        self.ack_label = QLabel("00")
        self.ack_label.setObjectName("acknowledged")

        ack_layout.addWidget(self.ack_label)

        counter_layout.addLayout(waiting_layout)
        counter_layout.addLayout(ack_layout)

        self.alarm_label = QLabel("NO ACTIVE ALARM")

        self.request_list = QListWidget()

        self.request_list.currentItemChanged.connect(
            self.update_buttons
        )

        # Request action buttons
        self.ack_button = QPushButton("Acknowledge")
        self.ack_button.setObjectName("ackButton")

        self.ack_button.clicked.connect(
            lambda: self.send_action("ack")
        )

        self.complete_button = QPushButton(
            "Complete Request"
        )

        self.complete_button.setObjectName(
            "completeButton"
        )

        self.complete_button.clicked.connect(
            lambda: self.send_action("complete")
        )

        self.ack_button.hide()
        self.complete_button.hide()

        action_layout = QHBoxLayout()
        action_layout.addWidget(self.ack_button)
        action_layout.addWidget(self.complete_button)

        # Utility buttons
        self.test_button = QPushButton("Test Speaker")

        self.test_button.clicked.connect(
            self.test_speaker
        )

        self.refresh_button = QPushButton(
            "Refresh Requests"
        )

        self.refresh_button.clicked.connect(
            self.sync_queue
        )

        utility_layout = QHBoxLayout()
        utility_layout.addWidget(self.test_button)
        utility_layout.addWidget(self.refresh_button)

        self.minimize_button = QPushButton(
            "Minimize to System Tray"
        )

        self.minimize_button.clicked.connect(
            self.hide
        )

        self.status_label = QLabel(
            "Initializing Desktop Agent..."
        )

        self.status_label.setWordWrap(True)

        layout.addWidget(title)
        layout.addWidget(subtitle)
        layout.addWidget(self.connection_label)
        layout.addLayout(counter_layout)
        layout.addWidget(self.alarm_label)
        layout.addWidget(QLabel("ACTIVE REQUESTS"))
        layout.addWidget(self.request_list)
        layout.addLayout(action_layout)
        layout.addLayout(utility_layout)
        layout.addWidget(self.minimize_button)
        layout.addWidget(self.status_label)

        self.setCentralWidget(central)

        self.setStyleSheet("""
            QMainWindow, QWidget {
                background-color: #0f172a;
                color: #e2e8f0;
                font-family: Segoe UI;
                font-size: 13px;
            }

            QLabel#title {
                color: #60a5fa;
                font-size: 20px;
                font-weight: bold;
            }

            QLabel#waiting {
                color: #fbbf24;
                font-size: 48px;
                font-weight: bold;
            }

            QLabel#acknowledged {
                color: #60a5fa;
                font-size: 48px;
                font-weight: bold;
            }

            QListWidget {
                background-color: #1e293b;
                border: 1px solid #334155;
                border-radius: 8px;
                padding: 8px;
            }

            QListWidget::item {
                padding: 12px;
                border-bottom: 1px solid #334155;
            }

            QListWidget::item:selected {
                background-color: #1d4ed8;
            }

            QPushButton {
                background-color: #2563eb;
                border: none;
                border-radius: 6px;
                padding: 12px;
                font-weight: bold;
            }

            QPushButton:hover {
                background-color: #1d4ed8;
            }

            QPushButton#ackButton {
                background-color: #d97706;
            }

            QPushButton#completeButton {
                background-color: #16a34a;
            }

            QPushButton:disabled {
                background-color: #334155;
                color: #64748b;
            }
        """)

        self.update_buttons()

    # =====================================
    # SYSTEM TRAY
    # =====================================

    def build_tray(self):

        icon = self.style().standardIcon(
            QStyle.StandardPixmap.SP_MessageBoxInformation
        )

        self.setWindowIcon(icon)

        self.tray = QSystemTrayIcon(icon, self)

        self.tray.setToolTip(APP_NAME)

        self.tray_menu = QMenu()

        open_action = QAction(
            "Open Security Agent", self
        )

        open_action.triggered.connect(
            self.show_window
        )

        test_action = QAction(
            "Test Speaker", self
        )

        test_action.triggered.connect(
            self.test_speaker
        )

        refresh_action = QAction(
            "Refresh Requests", self
        )

        refresh_action.triggered.connect(
            self.sync_queue
        )

        exit_action = QAction(
            "Exit Application", self
        )

        exit_action.triggered.connect(
            self.exit_app
        )

        self.tray_menu.addAction(open_action)
        self.tray_menu.addAction(test_action)
        self.tray_menu.addAction(refresh_action)
        self.tray_menu.addSeparator()
        self.tray_menu.addAction(exit_action)

        self.tray.setContextMenu(self.tray_menu)

        self.tray.activated.connect(
            self.tray_clicked
        )

        self.tray.show()

    def tray_clicked(self, reason):

        if reason == QSystemTrayIcon.ActivationReason.DoubleClick:
            self.show_window()

    def show_window(self):

        self.showNormal()
        self.raise_()
        self.activateWindow()

    # =====================================
    # SIGNAL CONNECTION
    # =====================================

    def connect_signals(self):

        self.client.connected.connect(
            self.on_connected
        )

        self.client.disconnected.connect(
            self.on_disconnected
        )

        self.client.event_received.connect(
            self.handle_event
        )

        self.client.error_received.connect(
            self.show_error
        )

        self.audio.error_received.connect(
            self.show_error
        )

        self.queue_received.connect(
            self.apply_queue
        )

        self.action_received.connect(
            self.apply_action
        )

        self.sync_failed.connect(
            self.on_sync_failed
        )

        self.action_failed.connect(
            self.on_action_failed
        )

    # =====================================
    # CONNECTION STATUS
    # =====================================

    def on_connected(self):

        self.connected = True

        self.connection_label.setText("● ONLINE")

        self.connection_label.setStyleSheet(
            "color: #22c55e;"
        )

        self.status_label.setText(
            "Connected to SAS Server"
        )

        self.sync_queue()

    def on_disconnected(self):

        self.connected = False

        self.connection_label.setText(
            "● OFFLINE - RECONNECTING"
        )

        self.connection_label.setStyleSheet(
            "color: #ef4444;"
        )

    def show_error(self, message):

        self.status_label.setText(str(message))

    # =====================================
    # REAL-TIME WEBSOCKET EVENT
    # =====================================

    def handle_event(self, data):

        event = data.get("event")

        if event == "new_alert":

            alert = data.get("alert", {})
            alert_id = alert.get("id")

            if alert_id is None:
                return

            self.revision += 1

            if alert_id not in self.alerts:

                self.alerts[alert_id] = alert

                self.status_label.setText(
                    f"New request received: #{alert_id}"
                )

                self.refresh_ui()

                # Play immediately if speaker is idle
                self.play_pending_alarm()

        elif event == "status_update":

            self.revision += 1

            self.update_alert_status(
                data.get("id"),
                data.get("status")
            )

            self.sync_queue()

    # =====================================
    # QUEUE SYNCHRONIZATION
    # =====================================

    def sync_queue(self):

        if self.syncing or self.exiting:
            return

        self.syncing = True

        revision = self.revision

        self.executor.submit(
            self.fetch_queue,
            revision
        )

    def fetch_queue(self, revision):

        try:

            data = self.api.get_queue()

            if not data.get("ok"):
                raise RuntimeError("Queue API failed")

            self.queue_received.emit({
                "revision": revision,
                "alerts": data.get("alerts", [])
            })

        except Exception as error:

            self.sync_failed.emit(str(error))

    def apply_queue(self, data):

        self.syncing = False

        if self.exiting:
            return

        # Ignore outdated queue responses
        if data["revision"] != self.revision:

            self.sync_queue()
            return

        self.alerts = {
            alert["id"]: alert
            for alert in data["alerts"]
        }

        self.last_played = {
            alert_id: timestamp
            for alert_id, timestamp in self.last_played.items()
            if alert_id in self.alerts
        }

        self.play_counts = {
            alert_id: count
            for alert_id, count in self.play_counts.items()
            if alert_id in self.alerts
        }

        self.refresh_ui()
        self.play_pending_alarm()

    def on_sync_failed(self, message):

        self.syncing = False

        self.status_label.setText(
            f"Queue Sync Failed: {message}"
        )

    # =====================================
    # ACKNOWLEDGE & COMPLETE
    # =====================================

    def selected_alert_id(self):

        item = self.request_list.currentItem()

        if item is None:
            return None

        return item.data(
            Qt.ItemDataRole.UserRole
        )

    def update_buttons(self, *args):

        alert_id = self.selected_alert_id()

        alert = self.alerts.get(alert_id, {})

        status = alert.get("status")

        self.ack_button.setEnabled(
            not self.action_busy
            and status == "Waiting"
        )

        self.complete_button.setEnabled(
            not self.action_busy
            and status == "Acknowledged"
        )

    def send_action(self, action):

        if self.action_busy or self.exiting:
            return

        alert_id = self.selected_alert_id()

        if alert_id is None:
            return

        self.action_busy = True

        self.update_buttons()

        self.status_label.setText(
            f"Processing request #{alert_id}..."
        )

        self.executor.submit(
            self.execute_action,
            alert_id,
            action
        )

    def execute_action(self, alert_id, action):

        try:

            data = self.api.send_action(
                alert_id,
                action
            )

            if not data.get("ok"):
                raise RuntimeError("Action failed")

            self.action_received.emit(data)

        except Exception as error:

            self.action_failed.emit(str(error))

    def apply_action(self, data):

        self.action_busy = False
        self.auto_completing.discard(data.get("id"))
        self.revision += 1

        self.update_alert_status(
            data.get("id"),
            data.get("status")
        )

        self.status_label.setText(
            f'Request #{data.get("id")} '
            f'{data.get("status")} successfully'
        )

        self.update_buttons()
        self.sync_queue()

    def on_action_failed(self, message):

        self.action_busy = False
        self.auto_completing.clear()

        self.status_label.setText(
            f"Action Failed: {message}"
        )

        self.update_buttons()
        self.sync_queue()

    def update_alert_status(self, alert_id, status):

        if alert_id in self.alerts:

            if status == "Completed":

                self.alerts.pop(alert_id, None)
                self.last_played.pop(alert_id, None)
                self.play_counts.pop(alert_id, None)

            else:

                current = self.alerts[alert_id].get("status")

                # Prevent an older response from
                # reverting an acknowledged request
                if current != "Acknowledged" or status != "Waiting":
                    self.alerts[alert_id]["status"] = status

        self.refresh_ui()
        self.play_pending_alarm()

    # =====================================
    # REFRESH INTERFACE
    # =====================================

    def refresh_ui(self):

        selected_id = self.selected_alert_id()

        self.request_list.blockSignals(True)
        self.request_list.clear()

        waiting = 0
        acknowledged = 0

        for alert in self.alerts.values():

            status = alert.get("status")

            if status == "Waiting":
                waiting += 1

            elif status == "Acknowledged":
                acknowledged += 1

            item = QListWidgetItem(
                f'#{alert["id"]} | '
                f'{alert.get("name", "")}\n'
                f'{status} | '
                f'{alert.get("time", "")}'
            )

            item.setData(
                Qt.ItemDataRole.UserRole,
                alert["id"]
            )

            self.request_list.addItem(item)

            if alert["id"] == selected_id:
                self.request_list.setCurrentItem(item)

        self.request_list.blockSignals(False)

        self.waiting_label.setText(
            str(waiting).zfill(2)
        )

        self.ack_label.setText(
            str(acknowledged).zfill(2)
        )

        self.tray.setToolTip(
            f"ASID SAS | {waiting} Waiting"
        )

        if waiting:

            self.alarm_label.setText(
                "● ALARM ACTIVE"
            )

            self.alarm_label.setStyleSheet(
                "color: #fbbf24; font-weight: bold;"
            )

        else:

            self.alarm_label.setText(
                "● NO ACTIVE ALARM"
            )

            self.alarm_label.setStyleSheet(
                "color: #22c55e;"
            )

        # Stop the current alarm if its request
        # has been acknowledged or completed
        if self.current_alarm_id is not None:

            current = self.alerts.get(
                self.current_alarm_id, {}
            )

            if current.get("status") != "Waiting":

                self.audio.stop()
                self.current_alarm_id = None

        self.update_buttons()

    # =====================================
    # ALARM MANAGEMENT
    # =====================================

    def play_pending_alarm(self):

        if self.exiting:
            return

        if self.audio.is_playing():
            return

        waiting = [
            alert
            for alert in self.alerts.values()
            if alert.get("status") == "Waiting"
        ]

        for alert in waiting:
            alert_id = alert["id"]
            if (
                self.play_counts.get(alert_id, 0) >= MAX_ALARM_REPEATS
                and alert_id not in self.auto_completing
            ):
                self.auto_completing.add(alert_id)
                self.executor.submit(
                    self.execute_action,
                    alert_id,
                    "complete"
                )

        if self.current_alarm_id is not None:
            alert_id = self.current_alarm_id
            alert = self.alerts.get(alert_id, {})

            if (
                alert.get("status") == "Waiting"
                and self.play_counts.get(alert_id, 0) >= MAX_ALARM_REPEATS
                and alert_id not in self.auto_completing
            ):
                self.auto_completing.add(alert_id)
                self.executor.submit(
                    self.execute_action,
                    alert_id,
                    "complete"
                )
            elif alert.get("status") == "Waiting":
                # Start the repeat interval after the MP3 has finished.
                self.last_played[alert_id] = (
                    monotonic() + ALARM_REPEAT_INTERVAL
                )

            self.current_alarm_id = None

        now = monotonic()

        if not waiting:

            self.current_alarm_id = None
            return

        eligible = [
            alert
            for alert in waiting
            if self.play_counts.get(alert["id"], 0) < MAX_ALARM_REPEATS
            if now - self.last_played.get(
                alert["id"], float("-inf")
            ) >= ALARM_REPEAT_INTERVAL
        ]

        if not eligible:
            return

        # Prioritize requests that have never
        # been played or were played longest ago
        eligible.sort(
            key=lambda alert: self.last_played.get(
                alert["id"], float("-inf")
            )
        )

        alert = eligible[0]

        self.current_alarm_id = alert["id"]

        self.last_played[alert["id"]] = now
        self.play_counts[alert["id"]] = (
            self.play_counts.get(alert["id"], 0) + 1
        )

        if not self.audio.play(alert.get("kind")):

            self.current_alarm_id = None

            self.status_label.setText(
                f'Failed to play alarm #{alert["id"]}'
            )

    def test_speaker(self):

        if any(
            alert.get("status") == "Waiting"
            for alert in self.alerts.values()
        ):

            self.status_label.setText(
                "Cannot test speaker during active alarm."
            )

            return

        self.current_alarm_id = None

        self.audio.test_speaker()

    # =====================================
    # APPLICATION EXIT
    # =====================================

    def closeEvent(self, event):

        if self.exiting:

            event.accept()
            return

        event.ignore()
        self.hide()

    def exit_app(self):

        self.exiting = True

        self.alarm_timer.stop()
        self.sync_timer.stop()

        self.audio.stop()

        self.client.stop()
        self.client.wait()

        self.executor.shutdown(
            wait=True,
            cancel_futures=True
        )

        self.tray.hide()

        QApplication.instance().quit()
