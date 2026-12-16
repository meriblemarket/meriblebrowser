"""
Merible Browser
----------------
A real desktop web browser built with PyQt5 + QtWebEngine.

- Launches with a splash playback of assets/intro.mp4.
- Home page is a native "speed dial" screen: small boxes linking to
  merible.com, google.com, and 3 extra slots you can fill in and
  rename yourself (right-click a box, or click an empty "+" box).
  Your edits are saved to links.json next to this script, so they
  persist between runs.
- Colors are defined once in COLORS below, pulled from merible.com's
  palette (placeholders until exact hex codes are confirmed — see
  the comment on COLORS).

Requirements (install once, on your own machine):
    pip install PyQt5 PyQtWebEngine PyQt5-sip

Run:
    python main.py

Build a standalone .exe (on Windows, see build_exe.bat):
    pyinstaller --noconfirm --onefile --windowed --name "Merible Browser" ^
        --add-data "assets;assets" main.py
"""

import json
import os
import sys

from PyQt5.QtCore import QUrl, Qt, QTimer, QSize
from PyQt5.QtGui import QFont
from PyQt5.QtWidgets import (
    QApplication,
    QMainWindow,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QGridLayout,
    QToolBar,
    QLineEdit,
    QAction,
    QStyle,
    QPushButton,
    QLabel,
    QStackedWidget,
    QDialog,
    QFormLayout,
    QDialogButtonBox,
    QMessageBox,
)
from PyQt5.QtWebEngineWidgets import QWebEngineView
from PyQt5.QtMultimedia import QMediaPlayer, QMediaContent
from PyQt5.QtMultimediaWidgets import QVideoWidget

APP_TITLE = "Merible Browser"

# When running as a plain script, bundled data (the intro video) lives next
# to this file. When running as a PyInstaller --onefile .exe, bundled data
# is unpacked to a temp folder at sys._MEIPASS instead, while user data
# (the editable links) should still live next to the actual .exe so it
# persists between runs.
if getattr(sys, "frozen", False):
    BUNDLE_DIR = sys._MEIPASS
    USER_DATA_DIR = os.path.dirname(sys.executable)
else:
    BUNDLE_DIR = os.path.dirname(os.path.abspath(__file__))
    USER_DATA_DIR = BUNDLE_DIR

INTRO_VIDEO = os.path.join(BUNDLE_DIR, "assets", "intro.mp4")
LINKS_FILE = os.path.join(USER_DATA_DIR, "links.json")

# ---------------------------------------------------------------------------
# COLORS: merible.com palette — dark background with neon blue/cyan and
# neon green as the primary accents, neon pink reserved for hover/highlight
# states, matching the site's look.
# ---------------------------------------------------------------------------
COLORS = {
    "background": "#0a0e17",   # near-black page background
    "surface": "#121a2b",      # tile / toolbar background
    "surface_hover": "#192436",
    "accent": "#00d9ff",       # neon blue/cyan — primary
    "accent_green": "#39ff88", # neon green — secondary accent
    "highlight": "#ff2fd6",    # neon pink — hover / highlight only
    "text": "#eef6ff",
    "text_muted": "#7d8ba3",
    "border": "#24314a",
}

DEFAULT_LINKS = [
    {"name": "Merible", "url": "https://merible.com"},
    {"name": "Google", "url": "https://google.com"},
    {"name": "Add Link", "url": ""},
    {"name": "Add Link", "url": ""},
    {"name": "Add Link", "url": ""},
]


def load_links():
    if os.path.exists(LINKS_FILE):
        try:
            with open(LINKS_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, list) and data:
                return data
        except (json.JSONDecodeError, OSError):
            pass
    return [dict(item) for item in DEFAULT_LINKS]


def save_links(links):
    try:
        with open(LINKS_FILE, "w", encoding="utf-8") as f:
            json.dump(links, f, indent=2)
    except OSError:
        pass


class EditLinkDialog(QDialog):
    """Small dialog to set a tile's display name and URL."""

    def __init__(self, parent, name="", url=""):
        super().__init__(parent)
        self.setWindowTitle("Edit Link")
        self.setMinimumWidth(320)

        self.name_edit = QLineEdit(name)
        self.url_edit = QLineEdit(url)
        self.url_edit.setPlaceholderText("https://example.com")

        form = QFormLayout()
        form.addRow("Name:", self.name_edit)
        form.addRow("URL:", self.url_edit)

        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)

        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(buttons)

    def values(self):
        return self.name_edit.text().strip(), self.url_edit.text().strip()


class SpeedDialTile(QPushButton):
    """One clickable box on the home screen. Right-click (or click when
    empty) to edit; left-click navigates when a URL is set."""

    def __init__(self, index, link, on_navigate, on_changed):
        super().__init__()
        self.index = index
        self.link = link
        self._on_navigate = on_navigate
        self._on_changed = on_changed

        self.setMinimumSize(QSize(160, 100))
        self.setCursor(Qt.PointingHandCursor)
        self.setFont(QFont("Segoe UI", 11))
        self.clicked.connect(self._handle_click)
        self._refresh()

    def _refresh(self):
        name = self.link.get("name") or "Add Link"
        url = self.link.get("url") or ""
        self.setText(name)
        self.setToolTip(url if url else "Right-click to set a link")
        empty = not url
        border = COLORS["border"] if empty else COLORS["accent"]
        text_color = COLORS["text_muted"] if empty else COLORS["text"]
        self.setStyleSheet(
            f"""
            QPushButton {{
                background-color: {COLORS['surface']};
                color: {text_color};
                border: 2px solid {border};
                border-radius: 10px;
                padding: 10px;
                font-weight: 600;
            }}
            QPushButton:hover {{
                background-color: {COLORS['surface_hover']};
                border-color: {COLORS['highlight']};
                color: {COLORS['text']};
            }}
            """
        )

    def _handle_click(self):
        if self.link.get("url"):
            self._on_navigate(self.link["url"])
        else:
            self._edit()

    def contextMenuEvent(self, event):
        self._edit()

    def _edit(self):
        dialog = EditLinkDialog(self, self.link.get("name", ""), self.link.get("url", ""))
        if dialog.exec_() == QDialog.Accepted:
            name, url = dialog.values()
            self.link["name"] = name or "Add Link"
            self.link["url"] = url
            self._refresh()
            self._on_changed()


class HomeScreen(QWidget):
    """Native speed-dial homepage: a grid of editable link boxes."""

    def __init__(self, on_navigate):
        super().__init__()
        self._on_navigate = on_navigate
        self.links = load_links()

        self.setStyleSheet(f"background-color: {COLORS['background']};")

        outer = QVBoxLayout(self)
        outer.setAlignment(Qt.AlignCenter)

        title = QLabel("Merible Browser")
        title.setAlignment(Qt.AlignCenter)
        title.setStyleSheet(
            f"color: {COLORS['accent']}; font-size: 28px; font-weight: 700; "
            f"letter-spacing: 1px;"
        )
        outer.addWidget(title)

        subtitle = QLabel("Click a box to go. Right-click a box to rename or set its link.")
        subtitle.setAlignment(Qt.AlignCenter)
        subtitle.setStyleSheet(
            f"color: {COLORS['accent_green']}; font-size: 13px; margin-bottom: 20px;"
        )
        outer.addWidget(subtitle)

        grid_container = QWidget()
        grid = QGridLayout(grid_container)
        grid.setSpacing(16)

        self.tiles = []
        columns = 3
        for i, link in enumerate(self.links):
            tile = SpeedDialTile(i, link, self._on_navigate, self._save)
            self.tiles.append(tile)
            grid.addWidget(tile, i // columns, i % columns)

        outer.addWidget(grid_container, alignment=Qt.AlignCenter)

    def _save(self):
        save_links(self.links)

    def refresh_styles(self):
        self.setStyleSheet(f"background-color: {COLORS['background']};")
        for tile in self.tiles:
            tile._refresh()


class SplashVideo(QWidget):
    """Plays the Merible intro video full-window, then signals done()."""

    def __init__(self, on_finished):
        super().__init__()
        self._on_finished = on_finished
        self._fired = False

        self.setWindowTitle(APP_TITLE)
        self.setStyleSheet("background-color: black;")
        self.resize(1280, 720)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        self.video_widget = QVideoWidget(self)
        layout.addWidget(self.video_widget)

        self.player = QMediaPlayer(self, QMediaPlayer.VideoSurface)
        self.player.setVideoOutput(self.video_widget)

        if os.path.exists(INTRO_VIDEO):
            self.player.setMedia(QMediaContent(QUrl.fromLocalFile(INTRO_VIDEO)))
            self.player.mediaStatusChanged.connect(self._on_status_changed)
            self.player.error.connect(lambda *_: self._finish())
            self.player.play()
        else:
            # No video found — skip straight to the browser.
            QTimer.singleShot(0, self._finish)

        # Safety net in case EndOfMedia never fires (codec issues, etc.)
        QTimer.singleShot(15000, self._finish)

        self.setFocusPolicy(Qt.StrongFocus)

    def mousePressEvent(self, event):
        self._finish()

    def keyPressEvent(self, event):
        self._finish()

    def _on_status_changed(self, status):
        if status == QMediaPlayer.EndOfMedia:
            self._finish()

    def _finish(self):
        if self._fired:
            return
        self._fired = True
        self.player.stop()
        self.close()
        self._on_finished()


class BrowserWindow(QMainWindow):
    HOME_INDEX = 0
    WEB_INDEX = 1

    def __init__(self):
        super().__init__()
        self.setWindowTitle(APP_TITLE)
        self.resize(1280, 800)

        self.stack = QStackedWidget()
        self.setCentralWidget(self.stack)

        self.home_screen = HomeScreen(on_navigate=self.navigate_to)
        self.web_view = QWebEngineView()

        self.stack.addWidget(self.home_screen)  # index 0
        self.stack.addWidget(self.web_view)      # index 1

        self._build_toolbar()

        self.web_view.urlChanged.connect(self._update_url_bar)
        self.web_view.loadFinished.connect(self._update_title)

        self.setStyleSheet(f"QMainWindow {{ background-color: {COLORS['background']}; }}")

        self.go_home()

    def _build_toolbar(self):
        toolbar = QToolBar("Navigation")
        toolbar.setMovable(False)
        toolbar.setStyleSheet(
            f"""
            QToolBar {{
                background-color: {COLORS['surface']};
                border: none;
                padding: 4px;
                spacing: 6px;
            }}
            QToolButton {{
                color: {COLORS['text']};
                border-radius: 6px;
                padding: 4px;
            }}
            QToolButton:hover {{
                background-color: {COLORS['surface_hover']};
                border: 1px solid {COLORS['highlight']};
            }}
            QLineEdit {{
                background-color: {COLORS['background']};
                color: {COLORS['text']};
                border: 1px solid {COLORS['border']};
                border-radius: 6px;
                padding: 6px 10px;
                selection-background-color: {COLORS['accent']};
            }}
            QLineEdit:focus {{
                border: 1px solid {COLORS['accent']};
            }}
            """
        )
        self.addToolBar(toolbar)

        style = self.style()

        back_action = QAction(style.standardIcon(QStyle.SP_ArrowBack), "Back", self)
        back_action.triggered.connect(self.web_view.back)
        toolbar.addAction(back_action)

        forward_action = QAction(style.standardIcon(QStyle.SP_ArrowForward), "Forward", self)
        forward_action.triggered.connect(self.web_view.forward)
        toolbar.addAction(forward_action)

        reload_action = QAction(style.standardIcon(QStyle.SP_BrowserReload), "Reload", self)
        reload_action.triggered.connect(self.web_view.reload)
        toolbar.addAction(reload_action)

        home_action = QAction(style.standardIcon(QStyle.SP_DirHomeIcon), "Home", self)
        home_action.triggered.connect(self.go_home)
        toolbar.addAction(home_action)

        self.url_bar = QLineEdit()
        self.url_bar.returnPressed.connect(self._navigate_to_typed_url)
        toolbar.addWidget(self.url_bar)

        go_action = QAction("Go", self)
        go_action.triggered.connect(self._navigate_to_typed_url)
        toolbar.addAction(go_action)

    def go_home(self):
        self.stack.setCurrentIndex(self.HOME_INDEX)
        self.url_bar.setText("")
        self.url_bar.setPlaceholderText("Home")
        self.setWindowTitle(APP_TITLE)

    def navigate_to(self, url: str):
        if not url:
            return
        if "://" not in url:
            url = "https://" + url
        self.stack.setCurrentIndex(self.WEB_INDEX)
        self.web_view.load(QUrl(url))

    def _navigate_to_typed_url(self):
        text = self.url_bar.text().strip()
        if not text:
            return
        if "://" not in text:
            if "." in text and " " not in text:
                text = "https://" + text
            else:
                text = "https://duckduckgo.com/?q=" + QUrl.toPercentEncoding(text).data().decode()
        self.stack.setCurrentIndex(self.WEB_INDEX)
        self.web_view.load(QUrl(text))

    def _update_url_bar(self, url):
        self.url_bar.setText(url.toString())
        self.url_bar.setCursorPosition(0)

    def _update_title(self, _ok):
        if self.stack.currentIndex() == self.WEB_INDEX:
            self.setWindowTitle(f"{self.web_view.title()} - {APP_TITLE}")


def main():
    app = QApplication(sys.argv)
    app.setApplicationName(APP_TITLE)

    browser_window = BrowserWindow()

    def show_browser():
        browser_window.show()

    splash = SplashVideo(on_finished=show_browser)
    splash.show()

    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
