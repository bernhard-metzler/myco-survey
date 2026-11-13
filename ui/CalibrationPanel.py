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

"""Side panel for managing image scale calibrations."""

from PyQt5.QtCore import Qt
from PyQt5.QtGui import QIntValidator
from PyQt5.QtWidgets import (QWidget, QLabel, QLineEdit, QGroupBox,
                             QGridLayout, QVBoxLayout, QPushButton,
                             QTableWidget, QHeaderView, QTableWidgetItem)


class CalibrationPanel(QWidget):
    """Panel listing stored calibrations and editing a new one."""

    def __init__(self, parent):
        super().__init__()
        self.parent = parent
        # Paint the stylesheet background (like the measurement panel)
        # instead of letting the lighter splitter shine through.
        self.setAttribute(Qt.WA_StyledBackground, True)

        self.calibrationTable = QTableWidget()
        self.calibrationTable.setSelectionMode(QTableWidget.SingleSelection)
        self.calibrationTable.setSelectionBehavior(QTableWidget.SelectRows)
        self.calibrationTable.setColumnCount(2)
        self.calibrationTable.setHorizontalHeaderLabels(
            [self.tr("Name"), self.tr("Scale")])
        self.calibrationTable.setColumnWidth(0, 200)
        self.calibrationTable.setColumnWidth(1, 100)
        self.calibrationTable.horizontalHeader().setSectionResizeMode(
            0, QHeaderView.Stretch)
        self.calibrationTable.verticalHeader().setVisible(False)
        self.calibrationTable.itemClicked.connect(self.selectionChanged)

        self.calibrationWidget = QGroupBox()
        self.edName = QLineEdit()
        edObjectDistanceVal = QIntValidator()
        edObjectDistanceVal.setRange(0, 1000)
        self.edObjectDistance = QLineEdit()
        self.edObjectDistance.setText("100")
        self.edObjectDistance.setAlignment(Qt.AlignRight)
        self.edObjectDistance.setValidator(edObjectDistanceVal)
        self.edImageDistance = QLineEdit()
        self.edImageDistance.setAlignment(Qt.AlignRight)
        self.edImageDistance.setEnabled(False)
        self.edScale = QLineEdit()
        self.edScale.setAlignment(Qt.AlignRight)
        self.edScale.setEnabled(False)
        self.calibrationWidget.setVisible(False)

        layout = QGridLayout(self.calibrationWidget)
        layout.addWidget(QLabel(self.tr("Name")), 0, 0)
        layout.addWidget(self.edName, 0, 1)
        layout.addWidget(QLabel(self.tr("Object Distance")), 1, 0)
        layout.addWidget(self.edObjectDistance, 1, 1)
        layout.addWidget(QLabel("um"), 1, 2)
        layout.addWidget(QLabel(self.tr("Image Distance")), 2, 0)
        layout.addWidget(self.edImageDistance, 2, 1)
        layout.addWidget(QLabel("px"), 2, 2)
        layout.addWidget(QLabel(self.tr("Scale")), 3, 0)
        layout.addWidget(self.edScale, 3, 1)

        self.btAdd = QPushButton(self.tr("Add"))
        self.btDelete = QPushButton(self.tr("Delete"))
        self.btDelete.setEnabled(False)
        self.btSave = QPushButton(self.tr("Save"))
        self.btSave.setEnabled(False)
        self.btSave.setVisible(False)
        self.btCancel = QPushButton(self.tr("Cancel"))
        self.btCancel.setVisible(False)

        # The buttons keep a distance to the panel edges, while the table
        # and the group box span the full width.
        buttonLayout = QVBoxLayout()
        buttonLayout.setContentsMargins(12, 12, 12, 12)
        buttonLayout.setSpacing(6)
        buttonLayout.addWidget(self.btAdd)
        buttonLayout.addWidget(self.btDelete)
        buttonLayout.addWidget(self.btSave)
        buttonLayout.addWidget(self.btCancel)

        panelLayout = QVBoxLayout()
        panelLayout.setContentsMargins(0, 0, 0, 0)
        panelLayout.setSpacing(0)
        panelLayout.addWidget(self.calibrationTable)
        panelLayout.addWidget(self.calibrationWidget)
        panelLayout.addLayout(buttonLayout)
        panelLayout.addStretch()
        self.setLayout(panelLayout)

    def updateTable(self):
        """Fill the table with the calibrations of the main window."""
        rowCount = len(self.parent.calibrationData)
        self.calibrationTable.setRowCount(rowCount)
        for row in range(rowCount):
            strName = self.parent.calibrationData[row]["Name"]
            strScale = "{:.3f}".format(
                self.parent.calibrationData[row]["Scale"])
            nameItem = QTableWidgetItem()
            nameItem.setText(strName)
            nameItem.setTextAlignment(Qt.AlignLeft | Qt.AlignVCenter)
            self.calibrationTable.setItem(row, 0, nameItem)
            scaleItem = QTableWidgetItem()
            scaleItem.setText(strScale)
            scaleItem.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
            self.calibrationTable.setItem(row, 1, scaleItem)

    def selectionChanged(self):
        """Enable the delete button only while a row is selected."""
        selectedIndexes = self.calibrationTable.selectedIndexes()
        if selectedIndexes:
            self.btDelete.setEnabled(True)
        else:
            self.btDelete.setEnabled(False)
