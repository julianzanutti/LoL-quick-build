"""LoL-QuickBuild: OBS-style overlay for League of Legends builds."""

import sys
import webbrowser
from pathlib import Path

from PySide6.QtWidgets import QApplication, QMainWindow, QFrame, QLabel, QPushButton, QVBoxLayout, QHBoxLayout
from PySide6.QtCore import Qt, QTimer, Signal, QObject, Property
from PySide6.QtGui import QFont, QColor

from typing import Union
from lol_quickbuild.core.lcu.session import LCUSession
from lol_quickbuild.core.services.build_url import BuildUrlService


class OverlayButton(QPushButton):
    def __init__(self, text: str, parent=None):
        super().__init__(text, parent)
        self.setObjectName("linkButton")
        self.setCursor(Qt.PointingHandCursor)
        self.setFixedHeight(44)


class StatusIndicator(QLabel):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(12, 12)
        self.setObjectName("statusIndicator")
        self._connected = False
        self._update_color()

    def setConnected(self, connected: bool):
        self._connected = connected
        self._update_color()

    def _update_color(self):
        color = "#4ade80" if self._connected else "#ef4444"
        self.setStyleSheet(f"""
            QLabel#statusIndicator {{
                background-color: {color};
                border-radius: 6px;
                border: 1px solid #333;
            }}
        """)

    connected = Property(bool, fget=lambda self: self._connected, fset=setConnected)


class ChampionSignal(QObject):
    updated = Signal(str, int)


class LoLQuickBuildWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self._drag_position = None
        self._current_champion_id: int = 0
        self._lcu_session: Union[LCUSession, None] = None
        self._build_service = BuildUrlService()
        self._champion_signal = ChampionSignal()
        self._lcu_connected = False

        self._setup_ui()
        self._load_styles()
        self._init_lcu()

        self._champion_signal.updated.connect(self._on_champion_updated)

    def _setup_ui(self):
        self.setWindowTitle("LoL QuickBuild")
        self.setFixedSize(320, 200)
        self.setWindowFlags(
            Qt.FramelessWindowHint |
            Qt.WindowStaysOnTopHint |
            Qt.Tool
        )
        self.setAttribute(Qt.WA_TranslucentBackground)

        container = QFrame()
        container.setObjectName("container")
        container.setFixedSize(320, 200)

        layout = QVBoxLayout(container)
        layout.setContentsMargins(20, 16, 20, 16)
        layout.setSpacing(10)

        header_layout = QHBoxLayout()

        self.status_indicator = StatusIndicator()
        header_layout.addWidget(self.status_indicator)

        self.champion_label = QLabel("Waiting for League of Legends...")
        self.champion_label.setObjectName("championName")
        self.champion_label.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)

        header_layout.addWidget(self.champion_label)
        header_layout.addStretch()

        layout.addLayout(header_layout)

        self.link_button = OverlayButton("GET BUILD")
        self.link_button.clicked.connect(self._on_build_clicked)
        layout.addWidget(self.link_button)

        tutorial_text = (
            "<b>How to use:</b><br>"
            "<span style='color: #aaaaaa;'>"
            "1. Open League of Legends client<br>"
            "2. Enter Champion Select<br>"
            "3. Click 'GET BUILD' to open OP.GG"
            "</span><br><br>"
            "<span style='color: #4a90e2; font-size: 11px;'>"
            "No API key needed — uses local lockfile"
            "</span>"
        )

        self.tutorial_label = QLabel(tutorial_text)
        self.tutorial_label.setObjectName("tutorialLabel")
        self.tutorial_label.setAlignment(Qt.AlignCenter)
        self.tutorial_label.setWordWrap(True)

        layout.addWidget(self.tutorial_label)

        self.setCentralWidget(container)

    def _load_styles(self):
        styles_path = Path(__file__).parent / "ui" / "resources" / "styles.qss"

        if not styles_path.exists():
            current_dir = Path.cwd()
            styles_path = current_dir / "src" / "lol_quickbuild" / "ui" / "resources" / "styles.qss"

        if styles_path.exists():
            with open(styles_path, 'r', encoding='utf-8') as f:
                self.setStyleSheet(f.read())
        else:
            print("[WARN] styles.qss not found at:", styles_path)

    def _init_lcu(self):
        try:
            from lol_quickbuild.utils.lockfile import parse_lockfile
            credentials = parse_lockfile()
            self._lcu_session = LCUSession(credentials)
            self._lcu_connected = True
            self._update_status_indicator()
        except FileNotFoundError:
            self.champion_label.setText("Waiting for League of Legends...")
            self.link_button.setEnabled(False)
            self._lcu_connected = False
            self._update_status_indicator()
        except Exception as e:
            print(f"[ERROR] LCU init failed: {e}")
            self.champion_label.setText("Connection error")
            self.link_button.setEnabled(False)
            self._lcu_connected = False
            self._update_status_indicator()

    def _update_status_indicator(self):
        self.status_indicator.setConnected(self._lcu_connected)

    def _start_polling(self):
        self.polling_timer = QTimer(self)
        self.polling_timer.timeout.connect(self._poll_lcu)
        self.polling_timer.start(2000)

    def _poll_lcu(self):
        if not self._lcu_session:
            return

        try:
            champion_id = self._lcu_session.get_current_champion()

            if champion_id and champion_id != self._current_champion_id:
                self._current_champion_id = champion_id
                champion_name = self._lcu_session.get_champion_name(champion_id)

                if champion_name:
                    self._champion_signal.updated.emit(champion_name, champion_id)
                else:
                    self.champion_label.setText(f"Champion #{champion_id}")

        except Exception as e:
            print(f"[ERROR] Polling failed: {e}")

    def _on_champion_updated(self, champion_name: str, champion_id: int):
        self.champion_label.setText(champion_name)
        self._current_champion_id = champion_id

    def _on_build_clicked(self):
        if self._current_champion_id:
            url = self._build_service.generate_url(self._current_champion_id)
            webbrowser.open(url)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self._drag_position = event.globalPosition().toPoint() - self.pos()
            event.accept()

    def mouseMoveEvent(self, event):
        if event.buttons() == Qt.LeftButton and self._drag_position:
            self.move(event.globalPosition().toPoint() - self._drag_position)
            event.accept()

    def mouseReleaseEvent(self, event):
        self._drag_position = None


class Application(QApplication):
    def __init__(self):
        super().__init__(sys.argv)
        self.setApplicationName("LoL QuickBuild")

        self.window = LoLQuickBuildWindow()
        self.window.show()
        self.window._start_polling()


def main():
    app = Application()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
