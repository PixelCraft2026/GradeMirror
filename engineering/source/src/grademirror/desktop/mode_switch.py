"""Mutually exclusive, keyboard accessible choices."""
from PySide6.QtCore import Signal
from PySide6.QtWidgets import QButtonGroup, QFrame, QHBoxLayout, QPushButton, QSizePolicy


class ModeSwitch(QFrame):
    currentIndexChanged = Signal(int)

    def __init__(self, values=('fast', 'fine')):
        super().__init__()
        self.setObjectName('modeSwitch')
        self._index = 0
        self.values = values
        self.buttons = []
        self.group = QButtonGroup(self)
        self.group.setExclusive(True)
        row = QHBoxLayout(self)
        row.setContentsMargins(3, 3, 3, 3)
        row.setSpacing(2)
        for i, _ in enumerate(values):
            button = QPushButton()
            button.setObjectName('modeOption')
            button.setCheckable(True)
            button.setAutoDefault(False)
            button.setMinimumHeight(26)
            button.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
            self.group.addButton(button, i)
            self.buttons.append(button)
            row.addWidget(button)
        self.buttons[0].setChecked(True)
        self.group.idClicked.connect(self.setCurrentIndex)

    def currentData(self):
        return self.values[self._index]

    def findData(self, value):
        return self.values.index(value) if value in self.values else -1

    def currentIndex(self):
        return self._index

    def setItemText(self, index, text):
        self.buttons[index].setText(text)
        self.buttons[index].setAccessibleName(text)

    def itemText(self, index):
        return self.buttons[index].text()

    def setCurrentIndex(self, index):
        if not 0 <= index < len(self.buttons):
            return
        self.buttons[index].setChecked(True)
        if self._index != index:
            self._index = index
            self.currentIndexChanged.emit(index)
