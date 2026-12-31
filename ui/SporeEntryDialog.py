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

"""Dialog for entering the reference spore sizes of a species."""

import numpy as np
from PyQt5.QtCore import Qt, QRegularExpression
from PyQt5.QtGui import QRegularExpressionValidator
from PyQt5.QtWidgets import (QDialog, QGridLayout, QHBoxLayout, QLabel,
                             QLineEdit, QPushButton, QDialogButtonBox,
                             QTableWidget,
                             QTableWidgetItem, QHeaderView,
                             QAbstractItemView, QAbstractScrollArea,
                             QSizePolicy, QStyledItemDelegate)

# Table layout as in the statistics table of the measurement panel: one
# column each for length, width and ratio, the row labels on the right.
STATISTIC_COUNT = 5
QUANTITY_COUNT = 3
LABEL_COLUMN = QUANTITY_COUNT


class NumberDelegate(QStyledItemDelegate):
    """Item delegate accepting only positive numbers with at most one
    decimal place (as shown in the comparison), with decimal point or
    comma."""

    def createEditor(self, parent, option, index):
        editor = QLineEdit(parent)
        editor.setValidator(QRegularExpressionValidator(
            QRegularExpression(r"\d{0,4}([.,]\d?)?"), editor))
        editor.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        return editor

    def updateEditorGeometry(self, editor, option, index):
        # The default geometry is reduced by the item padding of the style
        # sheet, which leaves almost no room for the text.
        editor.setGeometry(option.rect)


class SporeEntryDialog(QDialog):
    """Input of name, source and statistics of a reference species."""

    def __init__(self, existingNames=(), measurement=None, parent=None):
        """existingNames are the species already in the reference data;
        an entered name matching one of them (ignoring case) is marked.
        measurement is the 5x3 statistics array of the own measurement
        (see Project.getSporeStatistics()), which can be copied into the
        table; None if there is none."""
        super().__init__(parent)
        self.measurement = measurement

        self.setWindowTitle(self.tr("New Entry"))
        self.existingNames = {name.strip().casefold()
                              for name in existingNames}

        self.leName = QLineEdit()
        self.leSource = QLineEdit()

        self.statisticsTable = QTableWidget()
        self.statisticsTable.setSelectionMode(QTableWidget.NoSelection)
        self.statisticsTable.setColumnCount(QUANTITY_COUNT + 1)
        self.statisticsTable.setRowCount(STATISTIC_COUNT)
        self.statisticsTable.setHorizontalHeaderLabels(
            [self.tr("L"), self.tr("W"), self.tr("Q"), ""])
        for column in range(QUANTITY_COUNT):
            self.statisticsTable.setColumnWidth(column, 50)
        self.statisticsTable.horizontalHeader().setSectionResizeMode(
            LABEL_COLUMN, QHeaderView.Stretch)
        self.statisticsTable.verticalHeader().setVisible(False)
        self.statisticsTable.setItemDelegate(
            NumberDelegate(self.statisticsTable))
        # A value can be typed directly into the cell under the cursor
        self.statisticsTable.setEditTriggers(
            QAbstractItemView.AllEditTriggers)
        labels = [self.tr("Min"), "10% <", self.tr("Mean"), "10% >",
                  self.tr("Max")]
        for row in range(STATISTIC_COUNT):
            for column in range(QUANTITY_COUNT):
                item = QTableWidgetItem()
                item.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
                self.statisticsTable.setItem(row, column, item)
            labelItem = QTableWidgetItem(labels[row])
            labelItem.setFlags(Qt.ItemIsEnabled)    # not editable
            self.statisticsTable.setItem(row, LABEL_COLUMN, labelItem)
        self.statisticsTable.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.statisticsTable.setHorizontalScrollBarPolicy(
            Qt.ScrollBarAlwaysOff)
        self.statisticsTable.setSizeAdjustPolicy(
            QAbstractScrollArea.AdjustToContents)
        self.statisticsTable.setSizePolicy(
            QSizePolicy.Preferred, QSizePolicy.Fixed)

        self.btSaveCancel = QDialogButtonBox(
            QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        # The Qt translations are not loaded, so translate the texts here
        self.btSaveCancel.button(QDialogButtonBox.Save).setText(
            self.tr("Save"))
        self.btSaveCancel.button(QDialogButtonBox.Cancel).setText(
            self.tr("Cancel"))
        # Not part of the button box, which would place it next to the
        # cancel button; it is shown at the left edge instead.
        self.btApplyMeasurement = QPushButton(self.tr("Apply Measurement"))
        self.btApplyMeasurement.setAutoDefault(False)
        self.btApplyMeasurement.setEnabled(
            measurement is not None and not np.all(np.isnan(measurement)))
        self.btApplyMeasurement.clicked.connect(self.applyMeasurement)
        self.btSaveCancel.accepted.connect(self.accept)
        self.btSaveCancel.rejected.connect(self.reject)

        # An entry without a name cannot be found in the species list, and
        # a second entry with the same name could not be told apart
        self.leName.textChanged.connect(self.checkValidInput)
        self.checkValidInput()

        layout = QGridLayout(self)
        layout.addWidget(QLabel(self.tr("Name")), 0, 0)
        layout.addWidget(self.leName, 0, 1)
        layout.addWidget(QLabel(self.tr("Source")), 1, 0)
        layout.addWidget(self.leSource, 1, 1)
        layout.addWidget(self.statisticsTable, 2, 0, 1, 2)
        buttonLayout = QHBoxLayout()
        buttonLayout.addWidget(self.btApplyMeasurement)
        buttonLayout.addStretch()
        buttonLayout.addWidget(self.btSaveCancel)
        layout.addLayout(buttonLayout, 3, 0, 1, 2)

    def checkValidInput(self):
        """Enable the save button only if a new name is entered and mark a
        name that already exists."""
        duplicate = self.name().casefold() in self.existingNames
        self.btSaveCancel.button(QDialogButtonBox.Save).setEnabled(
            bool(self.name()) and not duplicate)
        # The red frame is defined in style/Myco.qss; the style has to be
        # applied again after the property changed.
        self.leName.setProperty("invalid", duplicate)
        self.leName.style().unpolish(self.leName)
        self.leName.style().polish(self.leName)
        # The tool tip also helps if the color cannot be told apart
        self.leName.setToolTip(
            self.tr("This name already exists.") if duplicate else "")

    def applyMeasurement(self):
        """Copy the statistics of the own measurement into the table.

        The values are rounded to one decimal place like the input; NaN
        values give empty cells.
        """
        for row in range(STATISTIC_COUNT):
            for column in range(QUANTITY_COUNT):
                value = self.measurement[row, column]
                text = ("" if np.isnan(value)
                        else "{:.1f}".format(value).replace(".", ","))
                self.statisticsTable.item(row, column).setText(text)

    def name(self):
        """Return the entered species name."""
        return self.leName.text().strip()

    def source(self):
        """Return the entered source of the values."""
        return self.leSource.text().strip()

    def statistics(self):
        """Return the entered values as 5x3 array.

        Same layout as Project.getSporeStatistics() (rows min, 10 %, mean,
        90 %, max; columns length, width, ratio); empty cells are NaN.
        """
        statistics = np.full((STATISTIC_COUNT, QUANTITY_COUNT), np.nan)
        for row in range(STATISTIC_COUNT):
            for column in range(QUANTITY_COUNT):
                text = self.statisticsTable.item(row, column).text()
                try:
                    statistics[row, column] = float(
                        text.strip().replace(",", "."))
                except ValueError:
                    pass
        return statistics
