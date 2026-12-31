# MycoSurvey - A program for measuring microscopic features of fungi
# Copyright (C) 2024 Bernhard Metzler
#
# This program is free software; you can redistribute it and/or modify it
# under the terms of the GNU General Public License as published by the Free
# Software Foundation; either version 3 of the License, or (at your option)
# any later version.
#
# This program is distributed in the hope that it will be useful, but WITHOUT
# ANY WARRANTY; without even the implied warranty of MERCHANTABILITY or
# FITNESS FOR A PARTICULAR PURPOSE. See the GNU General Public License for
# more details.
#
# You should have received a copy of the GNU General Public License along
# with this program; if not, see <http://www.gnu.org/licenses/>.

"""Dialog for editing the application settings."""

from PyQt5.QtWidgets import (QDialog, QGridLayout, QLabel, QLineEdit,
                             QPushButton, QDialogButtonBox,
                             QColorDialog, QSpinBox, QComboBox)

from ui import FileDialog


class SettingsDialog(QDialog):
    """Dialog for language, projects directory, line/font style and spore
    formula."""

    def __init__(self, parent=None):
        super().__init__(parent)

        self.setWindowTitle(self.tr("Settings"))
        self.setMinimumWidth(640)
        # The language names are shown in their own language
        self.cbLanguage = QComboBox()
        self.cbLanguage.addItem("English", userData="en")
        self.cbLanguage.addItem("Deutsch", userData="de")
        self.edProjectsDirectory = QLineEdit()
        self.btProjectsDirectory = QPushButton("...")
        self.btLineColor = QPushButton()
        self.sbLineSize = QSpinBox()
        self.sbLineSize.setMinimum(1)
        self.sbLineSize.setMaximum(10)
        self.btFontColor = QPushButton()
        self.sbFontSize = QSpinBox()
        self.sbFontSize.setMinimum(8)
        self.sbFontSize.setMaximum(20)
        self.cbSporeFormula = QComboBox()
        self.cbSporeFormula.addItem(self.tr("Simple"), userData="Simple")
        self.cbSporeFormula.addItem(self.tr("Normal"), userData="Normal")
        self.cbSporeFormula.addItem(self.tr("Extended"), userData="Extended")
        self.btSaveCancel = QDialogButtonBox()
        self.btSaveCancel.setStandardButtons(
            QDialogButtonBox.Cancel | QDialogButtonBox.Save)

        layout = QGridLayout(self)
        layout.addWidget(QLabel(self.tr("Language")), 0, 0)
        layout.addWidget(self.cbLanguage, 0, 1, 1, 4)
        layout.addWidget(QLabel(self.tr("Projects Directory")), 1, 0)
        layout.addWidget(self.edProjectsDirectory, 1, 1, 1, 3)
        layout.addWidget(self.btProjectsDirectory, 1, 4)
        layout.addWidget(QLabel(self.tr("Line Color")), 2, 0)
        layout.addWidget(self.btLineColor, 2, 1)
        layout.addWidget(QLabel(self.tr("Line Size")), 2, 3)
        layout.addWidget(self.sbLineSize, 2, 4)
        layout.addWidget(QLabel(self.tr("Font Color")), 3, 0)
        layout.addWidget(self.btFontColor, 3, 1)
        layout.addWidget(QLabel(self.tr("Font Size")), 3, 3)
        layout.addWidget(self.sbFontSize, 3, 4)
        layout.addWidget(QLabel(self.tr("Spore Formula")), 4, 0)
        layout.addWidget(self.cbSporeFormula, 4, 1, 1, 4)
        layout.addWidget(self.btSaveCancel, 5, 0, 1, 5)

        self.btProjectsDirectory.clicked.connect(self.selectProjectsDirectory)
        self.btLineColor.clicked.connect(self.selectLineColor)
        self.btFontColor.clicked.connect(self.selectFontColor)
        self.btSaveCancel.accepted.connect(self.accept)
        self.btSaveCancel.rejected.connect(self.reject)

    def selectProjectsDirectory(self):
        directoryName = FileDialog.getExistingDirectory(
            self, self.tr("Select Projects Directory"),
            self.edProjectsDirectory.text())
        if directoryName:
            self.edProjectsDirectory.setText(directoryName)

    def selectLineColor(self):
        color = QColorDialog.getColor()
        if color.isValid():
            self.btLineColor.setStyleSheet(
                "background-color: " + color.name())

    def selectFontColor(self):
        color = QColorDialog.getColor()
        if color.isValid():
            self.btFontColor.setStyleSheet(
                "background-color: " + color.name())
