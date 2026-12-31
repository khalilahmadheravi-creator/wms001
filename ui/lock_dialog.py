# -*- coding: utf-8 -*-
"""پنجره‌ی قفل ورود به برنامه."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QDialog, QFrame, QHBoxLayout, QLabel, QLineEdit, QPushButton,
                               QVBoxLayout)

from . import icons
from .page_settings import hash_password
from .theme import NAVY


class LockDialog(QDialog):
    def __init__(self, db, parent=None):
        super().__init__(parent)
        self.db = db
        self.setWindowTitle("قفل برنامه")
        self.setModal(True)
        self.setLayoutDirection(Qt.RightToLeft)
        self.setFixedSize(420, 330)
        self.setStyleSheet("QDialog { background: #0B2545; }")

        root = QVBoxLayout(self)
        root.setContentsMargins(26, 26, 26, 26)
        root.setSpacing(12)

        panel = QFrame()
        panel.setObjectName("LockPanel")
        pl = QVBoxLayout(panel)
        pl.setContentsMargins(24, 22, 24, 22)
        pl.setSpacing(10)

        ic = QLabel()
        ic.setAlignment(Qt.AlignCenter)
        ic.setPixmap(icons.svg_pixmap("lock", NAVY, 40, 1.8))
        pl.addWidget(ic)

        title = QLabel("برنامه قفل است")
        title.setObjectName("LockTitle")
        title.setAlignment(Qt.AlignCenter)
        pl.addWidget(title)

        sub = QLabel("برای ورود، رمز عبور را وارد کنید.")
        sub.setObjectName("SectionHint")
        sub.setAlignment(Qt.AlignCenter)
        pl.addWidget(sub)

        self.input = QLineEdit()
        self.input.setObjectName("LockInput")
        self.input.setEchoMode(QLineEdit.Password)
        self.input.setPlaceholderText("رمز عبور")
        self.input.returnPressed.connect(self._try_unlock)
        pl.addWidget(self.input)

        self.err = QLabel("")
        self.err.setObjectName("FieldError")
        self.err.setAlignment(Qt.AlignCenter)
        self.err.setVisible(False)
        pl.addWidget(self.err)

        self.btn = QPushButton("  ورود به برنامه")
        self.btn.setObjectName("Primary")
        self.btn.setIcon(icons.icon("unlock", "#FFFFFF", 16))
        self.btn.setMinimumHeight(40)
        self.btn.setCursor(Qt.PointingHandCursor)
        self.btn.clicked.connect(self._try_unlock)
        pl.addWidget(self.btn)

        root.addWidget(panel)
        self.input.setFocus()

    def _try_unlock(self):
        pw = self.input.text()
        stored = self.db.get_setting("lock_hash", "")
        if stored and hash_password(pw) == stored:
            self.accept()
        else:
            self.err.setText("رمز عبور نادرست است. دوباره تلاش کنید.")
            self.err.setVisible(True)
            self.input.selectAll()
            self.input.setFocus()
