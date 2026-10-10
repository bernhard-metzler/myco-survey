# MycoSurvey - A program for measuring microscopic features of fungi
# Copyright (C) 2024 Bernhard Metzler
#
# This program is free software; you can redistribute it an d /or modify it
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

"""Dialog for creating a new measurement project."""

import os

from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import (QDialog, QGridLayout, QLabel, QFileDialog,
                             QPushButton, QDialogButtonBox, QComboBox,
                             QListWidget, QListWidgetItem)


class NewProjectDialog(QDialog):
    """Dialog for selecting the images and calibration of a new project."""

    def __init__(self, parent, projectsDirectory):
        super().__init__(parent)

        self.parent = parent
        self.setWindowTitle(self.tr("New Project"))
        self.setMinimumWidth(640)
        self.projectsDirectory = projectsDirectory

        self.lwImageFiles = QListWidget()
        self.btAddImages = QPushButton(self.tr("Add Images"))
        self.btRemoveImage = QPushButton(self.tr("Remove Image"))
        self.btRemoveImage.setEnabled(False)
        self.cbCalibration = QComboBox()
        for calibration in parent.calibrationData:
            name = calibration["Name"]
            self.cbCalibration.addItem(name, calibration)
        self.btOkCancel = QDialogButtonBox()
        self.btOkCancel.setStandardButtons(
            QDialogButtonBox.Cancel | QDialogButtonBox.Ok)
        self.btOkCancel.button(QDialogButtonBox.Ok).setEnabled(False)

        layout = QGridLayout(self)
        layout.addWidget(QLabel(self.tr("Images")), 0, 0, Qt.AlignTop)
        layout.addWidget(self.lwImageFiles, 0, 1, 1, 2)
        layout.addWidget(self.btAddImages, 1, 1)
        layout.addWidget(self.btRemoveImage, 1, 2)
        layout.addWidget(QLabel(self.tr("Calibration")), 2, 0)
        layout.addWidget(self.cbCalibration, 2, 1, 1, 2)
        layout.addWidget(self.btOkCancel, 3, 0, 1, 3)

        self.btAddImages.clicked.connect(self.selectImageFiles)
        self.btRemoveImage.clicked.connect(self.removeImage)
        self.btOkCancel.accepted.connect(self.accept)
        self.btOkCancel.rejected.connect(self.reject)
        self.lwImageFiles.itemEntered.connect(self.checkValidInput)
        self.lwImageFiles.itemSelectionChanged.connect(
            self.imageSelectionChanged)

    def selectImageFiles(self):
        """Let the user pick image files and add them to the list."""
        options = QFileDialog.Options()
        fileNames, _ = QFileDialog.getOpenFileNames(
            self, self.tr("Select Images"), self.projectsDirectory,
            self.tr("Images (*.jpeg *.JPEG *.jpg *.JPG *.bmp *.BMP)"),
            options=options)
        for fileName in fileNames:
            item = QListWidgetItem()
            shortFileName, _ = os.path.splitext(os.path.basename(fileName))
            item.setText(shortFileName)
            item.setToolTip(fileName)
            self.lwImageFiles.addItem(item)
        if fileNames:
            self.btOkCancel.button(QDialogButtonBox.Ok).setEnabled(True)

    def checkValidInput(self):
        """Enable the OK button only if at least one image is listed."""
        mode = self.lwImageFiles.count() > 0
        self.btOkCancel.button(QDialogButtonBox.Ok).setEnabled(mode)

    def imageSelectionChanged(self):
        selectedIndexes = self.lwImageFiles.selectedIndexes()
        mode = bool(selectedIndexes)
        self.btRemoveImage.setEnabled(mode)

    def removeImage(self):
        selectedItems = self.lwImageFiles.selectedItems()
        self.lwImageFiles.takeItem(self.lwImageFiles.row(selectedItems[0]))
        self.checkValidInput()
