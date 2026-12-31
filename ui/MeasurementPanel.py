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

"""Side panel listing the measurements and their statistics."""

import numpy as np
from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QPushButton, QTableWidget,
                             QTableWidgetItem, QHeaderView, QTabWidget,
                             QAbstractScrollArea, QSizePolicy)


class SporeMeasurementPage(QWidget):
    """Tab page with spore measurements (length, width, ratio)."""

    def __init__(self, parent):
        super().__init__()

        self.measurementTable = QTableWidget()
        self.measurementTable.setSelectionMode(QTableWidget.NoSelection)
        self.measurementTable.setColumnCount(4)
        self.measurementTable.setHorizontalHeaderLabels(
            [self.tr("L"), self.tr("W"), self.tr("Q"), ""])
        self.measurementTable.setColumnWidth(0, 50)
        self.measurementTable.setColumnWidth(1, 50)
        self.measurementTable.setColumnWidth(2, 50)
        self.measurementTable.horizontalHeader().setSectionResizeMode(
            3, QHeaderView.Stretch)
        self.measurementTable.verticalHeader().setVisible(False)

        self.statisticsTable = QTableWidget()
        self.statisticsTable.setSelectionMode(QTableWidget.NoSelection)
        self.statisticsTable.setColumnCount(4)
        self.statisticsTable.setHorizontalHeaderLabels(
            [self.tr("L"), self.tr("W"), self.tr("Q"), ""])
        self.statisticsTable.setColumnWidth(0, 50)
        self.statisticsTable.setColumnWidth(1, 50)
        self.statisticsTable.setColumnWidth(2, 50)
        self.statisticsTable.horizontalHeader().setSectionResizeMode(
            3, QHeaderView.Stretch)
        self.statisticsTable.setRowCount(5)
        self.statisticsTable.setItem(0, 3, QTableWidgetItem(self.tr("Min")))
        self.statisticsTable.setItem(1, 3, QTableWidgetItem("10% <"))
        self.statisticsTable.setItem(2, 3, QTableWidgetItem(self.tr("Mean")))
        self.statisticsTable.setItem(3, 3, QTableWidgetItem("10% >"))
        self.statisticsTable.setItem(4, 3, QTableWidgetItem(self.tr("Max")))
        self.statisticsTable.verticalHeader().setVisible(False)
        self.statisticsTable.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.statisticsTable.setHorizontalScrollBarPolicy(
            Qt.ScrollBarAlwaysOff)
        self.statisticsTable.setSizeAdjustPolicy(
            QAbstractScrollArea.AdjustToContents)
        self.statisticsTable.setSizePolicy(
            QSizePolicy.Preferred, QSizePolicy.Fixed)

        self.btCopyFormula = QPushButton(self.tr("Copy Formula"))
        self.btShowDiagram = QPushButton(self.tr("Show Diagram"))
        self.btCompareSpores = QPushButton(self.tr("Compare Spores"))

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(self.measurementTable)
        layout.addWidget(self.statisticsTable)
        # The buttons keep a distance to the panel edges, while the tables
        # span the full width.
        buttonLayout = QVBoxLayout()
        buttonLayout.setContentsMargins(12, 12, 12, 12)
        buttonLayout.setSpacing(8)
        buttonLayout.addWidget(self.btCopyFormula)
        buttonLayout.addWidget(self.btShowDiagram)
        buttonLayout.addWidget(self.btCompareSpores)
        layout.addLayout(buttonLayout)
        self.setLayout(layout)

    def addMeasurement(self, length, width, ratio):
        """Append a row with one spore measurement."""
        lengthItem = QTableWidgetItem()
        strLength = "{:.1f}".format(length)
        lengthItem.setText(strLength)
        lengthItem.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
        widthItem = QTableWidgetItem()
        strWidth = "{:.1f}".format(width)
        widthItem.setText(strWidth)
        widthItem.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
        ratioItem = QTableWidgetItem()
        strRatio = "{:.1f}".format(ratio)
        ratioItem.setText(strRatio)
        ratioItem.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)

        row = self.measurementTable.rowCount()
        self.measurementTable.insertRow(row)
        self.measurementTable.setItem(row, 0, lengthItem)
        self.measurementTable.setItem(row, 1, widthItem)
        self.measurementTable.setItem(row, 2, ratioItem)

    def removeMeasurement(self):
        """Remove the last measurement row."""
        row = self.measurementTable.rowCount() - 1
        self.measurementTable.removeRow(row)

    def updateStatistics(self, statistics):
        """Show a 5x3 statistics array; NaN values are left blank."""
        for row in range(5):
            for column in range(3):
                item = QTableWidgetItem()
                value = statistics[row, column]
                if np.isnan(value):
                    strItem = ""
                else:
                    strItem = "{:.1f}".format(value)
                item.setText(strItem)
                item.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
                self.statisticsTable.setItem(row, column, item)


class LengthMeasurementPage(QWidget):
    """Tab page with length measurements."""

    def __init__(self, parent):
        super().__init__()

        self.measurementTable = QTableWidget()
        self.measurementTable.setSelectionMode(QTableWidget.NoSelection)
        self.measurementTable.setColumnCount(2)
        self.measurementTable.setHorizontalHeaderLabels([self.tr("L"), ""])
        self.measurementTable.setColumnWidth(0, 50)
        self.measurementTable.horizontalHeader().setSectionResizeMode(
            1, QHeaderView.Stretch)
        self.measurementTable.verticalHeader().setVisible(False)

        self.statisticsTable = QTableWidget()
        self.statisticsTable.setSelectionMode(QTableWidget.NoSelection)
        self.statisticsTable.setColumnCount(2)
        self.statisticsTable.setHorizontalHeaderLabels([self.tr("L"), ""])
        self.statisticsTable.setColumnWidth(0, 50)
        self.statisticsTable.horizontalHeader().setSectionResizeMode(
            1, QHeaderView.Stretch)
        self.statisticsTable.setRowCount(5)
        self.statisticsTable.setItem(0, 1, QTableWidgetItem(self.tr("Min")))
        self.statisticsTable.setItem(1, 1, QTableWidgetItem("10% <"))
        self.statisticsTable.setItem(2, 1, QTableWidgetItem(self.tr("Mean")))
        self.statisticsTable.setItem(3, 1, QTableWidgetItem("10% >"))
        self.statisticsTable.setItem(4, 1, QTableWidgetItem(self.tr("Max")))
        self.statisticsTable.verticalHeader().setVisible(False)
        self.statisticsTable.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.statisticsTable.setHorizontalScrollBarPolicy(
            Qt.ScrollBarAlwaysOff)
        self.statisticsTable.setSizeAdjustPolicy(
            QAbstractScrollArea.AdjustToContents)
        self.statisticsTable.setSizePolicy(
            QSizePolicy.Preferred, QSizePolicy.Fixed)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(self.measurementTable)
        layout.addWidget(self.statisticsTable)
        self.setLayout(layout)

    def addMeasurement(self, length):
        """Append a row with one length measurement."""
        lengthItem = QTableWidgetItem()
        strLength = "{:.1f}".format(length)
        lengthItem.setText(strLength)
        lengthItem.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)

        row = self.measurementTable.rowCount()
        self.measurementTable.insertRow(row)
        self.measurementTable.setItem(row, 0, lengthItem)

    def removeMeasurement(self):
        """Remove the last measurement row."""
        row = self.measurementTable.rowCount() - 1
        self.measurementTable.removeRow(row)

    def updateStatistics(self, statistics):
        """Show a 5x1 statistics array; NaN values are left blank."""
        for row in range(5):
            item = QTableWidgetItem()
            value = statistics[row, 0]
            if np.isnan(value):
                strItem = ""
            else:
                strItem = "{:.1f}".format(value)
            item.setText(strItem)
            item.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
            self.statisticsTable.setItem(row, 0, item)


class MeasurementPanel(QTabWidget):
    """Tab widget combining the spore and length measurement pages."""

    def __init__(self, parent):
        super().__init__()

        self.sporePage = SporeMeasurementPage(self)
        self.lengthPage = LengthMeasurementPage(self)
        self.addTab(self.sporePage, self.tr("SPORES"))
        self.addTab(self.lengthPage, self.tr("LENGTHS"))

    def resetPanel(self):
        """Clear all measurements and statistics."""
        self.sporePage.measurementTable.setRowCount(0)
        self.lengthPage.measurementTable.setRowCount(0)
        for row in range(5):
            self.lengthPage.statisticsTable.setItem(
                row, 0, QTableWidgetItem(""))
            self.sporePage.statisticsTable.setItem(
                row, 0, QTableWidgetItem(""))
            self.sporePage.statisticsTable.setItem(
                row, 1, QTableWidgetItem(""))
            self.sporePage.statisticsTable.setItem(
                row, 2, QTableWidgetItem(""))
        self.setCurrentIndex(0)
