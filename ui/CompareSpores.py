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

"""Dialog comparing the measured spores with reference spore sizes."""

import csv
import io
import os

import numpy as np
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QBrush, QColor
from PyQt5.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout,
                             QDialogButtonBox, QTableWidget,
                             QTableWidgetItem, QAbstractScrollArea,
                             QSizePolicy, QComboBox, QHeaderView,
                             QPushButton, QMessageBox)

from ui.SporeEntryDialog import SporeEntryDialog

# Reference spore sizes: one species per row, name in the first column.
# The file is created with only the header if it does not exist.
SPORES_FILE_PATH = "data/SporesData.csv"
SPORES_FILE_HEADER = ("Name;L1;L2;L3;L4;L5;W1;W2;W3;W4;W5;"
                      "Q1;Q2;Q3;Q4;Q5;Source\n")

# Colors of the table header in the application style (style/Myco.qss)
HEADER_COLOR = "#3b3b3d"
HEADER_TEXT_COLOR = "#909092"

# Text colors of the difference row: the mean is only informative, the
# other values show whether the measurement lies within the reference
# range. Muted to suit the dark style, readable on the table background.
NEUTRAL_TEXT_COLOR = "#909092"
INSIDE_TEXT_COLOR = "#8fae8b"     # grayish green
OUTSIDE_TEXT_COLOR = "#c48b8b"    # grayish red

# Table rows: quantity (L, W, Q), statistic (min ... max), measured values,
# reference values and their difference. Each quantity spans one column per
# statistic; the first column holds the row labels.
QUANTITY_ROW = 0
STATISTIC_ROW = 1
MEASUREMENT_ROW = 2
REFERENCE_ROW = 3
DIFFERENCE_ROW = 4
STATISTIC_COUNT = 5
QUANTITY_COUNT = 3
# Statistics in the order of the columns: lower limits, mean, upper limits
LOWER_STATISTICS = (0, 1)    # min, 10 %
MEAN_STATISTIC = 2
LABEL_COLUMN = 0
FIRST_VALUE_COLUMN = 1


class CompareSporesDialog(QDialog):
    """Comparison of the spore measurements with reference data.

    statistics is the array returned by Project.getSporeStatistics()
    (rows min, 10 %, mean, 90 %, max; columns length, width, ratio).
    """

    def __init__(self, statistics, parent=None):
        super().__init__(parent)

        self.setWindowTitle(self.tr("Compare Spores"))

        valueColumnCount = QUANTITY_COUNT * STATISTIC_COUNT
        self.statisticsTable = QTableWidget()
        self.statisticsTable.setSelectionMode(QTableWidget.NoSelection)
        self.statisticsTable.setRowCount(DIFFERENCE_ROW + 1)
        self.statisticsTable.setColumnCount(
            FIRST_VALUE_COLUMN + valueColumnCount)
        # The first two rows act as header; a QHeaderView cannot span
        # several columns, so the real header is hidden.
        self.statisticsTable.horizontalHeader().setVisible(False)
        self.statisticsTable.verticalHeader().setVisible(False)
        self.statisticsTable.horizontalHeader().setDefaultSectionSize(50)
        self.statisticsTable.horizontalHeader().setMinimumSectionSize(50)
        self.statisticsTable.horizontalHeader().setSectionResizeMode(
            QHeaderView.Stretch)
        self.statisticsTable.horizontalHeader().setSectionResizeMode(
            LABEL_COLUMN, QHeaderView.ResizeToContents)
        self.statisticsTable.setSpan(QUANTITY_ROW, LABEL_COLUMN, 2, 1)
        self.statisticsTable.setItem(QUANTITY_ROW, LABEL_COLUMN,
                                     self.headerItem(""))
        for row, text in ((MEASUREMENT_ROW, self.tr("Measurement")),
                          (REFERENCE_ROW, self.tr("Comparison")),
                          (DIFFERENCE_ROW, self.tr("Difference"))):
            self.statisticsTable.setItem(row, LABEL_COLUMN,
                                         self.headerItem(text))
        quantities = [self.tr("L"), self.tr("W"), self.tr("Q")]
        labels = [self.tr("Min"), "10% <", self.tr("Mean"), "10% >",
                  self.tr("Max")]
        for quantity, quantityText in enumerate(quantities):
            firstColumn = FIRST_VALUE_COLUMN + quantity * STATISTIC_COUNT
            self.statisticsTable.setSpan(QUANTITY_ROW, firstColumn,
                                         1, STATISTIC_COUNT)
            self.statisticsTable.setItem(QUANTITY_ROW, firstColumn,
                                         self.headerItem(quantityText))
            for statistic, label in enumerate(labels):
                self.statisticsTable.setItem(STATISTIC_ROW,
                                             firstColumn + statistic,
                                             self.headerItem(label))
        self.statisticsTable.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.statisticsTable.setHorizontalScrollBarPolicy(
            Qt.ScrollBarAlwaysOff)
        self.statisticsTable.setSizeAdjustPolicy(
            QAbstractScrollArea.AdjustToContents)
        self.statisticsTable.setSizePolicy(
            QSizePolicy.Preferred, QSizePolicy.Fixed)
        # Stretched sections do not report their minimum size, so all
        # columns have to fit into the minimum width of the table.
        self.statisticsTable.setMinimumWidth(
            self.statisticsTable.sizeHintForColumn(LABEL_COLUMN)
            + valueColumnCount
            * self.statisticsTable.horizontalHeader().minimumSectionSize()
            + 2 * self.statisticsTable.frameWidth())
        self.setStatistics(statistics, MEASUREMENT_ROW)
        self.measurementStatistics = statistics

        # Reference statistics in the order of the combo box entries; the
        # first entry is empty. Typed text is only used to find an entry.
        self.cbSpecies = QComboBox()
        self.cbSpecies.addItem("")
        self.referenceStatistics = [np.full((5, 3), np.nan)]
        for name, referenceStatistics in self.loadReferenceData():
            self.cbSpecies.addItem(name)
            self.referenceStatistics.append(referenceStatistics)
        self.cbSpecies.setEditable(True)
        self.cbSpecies.setInsertPolicy(QComboBox.NoInsert)
        self.cbSpecies.currentIndexChanged.connect(self.showReference)
        self.cbSpecies.lineEdit().editingFinished.connect(
            self.restoreSpeciesText)

        self.btNewEntry = QPushButton(self.tr("New Entry"))
        self.btDeleteEntry = QPushButton(self.tr("Delete Entry"))
        # The buttons must not react to the Enter key of the combo box
        for button in (self.btNewEntry, self.btDeleteEntry):
            button.setAutoDefault(False)
        self.btNewEntry.clicked.connect(self.newEntry)
        self.btDeleteEntry.clicked.connect(self.deleteEntry)

        self.showReference(self.cbSpecies.currentIndex())

        self.btClose = QDialogButtonBox(QDialogButtonBox.Close)
        # The Qt translations are not loaded, so translate the text here
        self.btClose.button(QDialogButtonBox.Close).setText(self.tr("Close"))
        # Otherwise the Enter key of the combo box would close the dialog
        self.btClose.button(QDialogButtonBox.Close).setAutoDefault(False)
        self.btClose.rejected.connect(self.reject)

        # The table and the controls below it keep the same distance to the
        # dialog edges, so they are aligned on the left and right.
        layout = QVBoxLayout(self)
        layout.setContentsMargins(11, 11, 11, 11)
        layout.setSpacing(0)
        layout.addWidget(self.statisticsTable)
        controlLayout = QVBoxLayout()
        controlLayout.setContentsMargins(0, 6, 0, 0)
        controlLayout.setSpacing(4)
        speciesLayout = QHBoxLayout()
        speciesLayout.addWidget(self.cbSpecies, 1)
        speciesLayout.addWidget(self.btNewEntry)
        speciesLayout.addWidget(self.btDeleteEntry)
        controlLayout.addLayout(speciesLayout)
        controlLayout.addWidget(self.btClose)
        layout.addLayout(controlLayout)
        layout.addStretch()

        # All buttons get the width of the widest one; it depends on the
        # language, so it is taken from the translated texts. This has to
        # be done after the layout is complete: the style sheet sets a
        # minimum width for buttons in a button box when they are placed
        # in the dialog, and its padding adds to the width.
        self.ensurePolished()
        buttons = [self.btNewEntry, self.btDeleteEntry,
                   self.btClose.button(QDialogButtonBox.Close)]
        buttonWidth = max(button.sizeHint().width() for button in buttons)
        for button in buttons:
            button.setMinimumWidth(buttonWidth)

    @staticmethod
    def loadReferenceData():
        """Return a list of (name, statistics) from the reference file.

        Each row of the file holds the name and then five values each for
        length, width and ratio (min, 10 %, mean, 90 %, max) with decimal
        comma. The last column (Source) names the origin of the values and
        is not read here. statistics is a 5x3 array like
        Project.getSporeStatistics();
        empty or invalid values are NaN. A missing file is created empty
        (see createReferenceFile()); an unreadable file gives an empty
        list.
        """
        data = []
        try:
            if not os.path.exists(SPORES_FILE_PATH):
                CompareSporesDialog.createReferenceFile()
            with open(SPORES_FILE_PATH, encoding="utf-8", newline="") as file:
                reader = csv.reader(file, delimiter=";")
                next(reader, None)    # header
                for row in reader:
                    if not row or not row[0].strip():
                        continue
                    statistics = np.full((5, 3), np.nan)
                    for column in range(3):
                        for statisticsRow in range(5):
                            index = 1 + 5 * column + statisticsRow
                            if index >= len(row):
                                continue
                            try:
                                statistics[statisticsRow, column] = float(
                                    row[index].strip().replace(",", "."))
                            except ValueError:
                                pass
                    data.append((row[0].strip(), statistics))
        except (OSError, UnicodeDecodeError, csv.Error):
            return []
        return data

    @staticmethod
    def removeReferenceEntry(name, occurrence):
        """Remove a species from the reference file.

        occurrence counts the rows with the same name before the one to
        remove (0 for the first). All other lines are kept unchanged. The
        file is replaced in a single step, so it is never left truncated.
        Returns False if there is no such row. Raises OSError,
        UnicodeDecodeError or csv.Error if the file cannot be read or
        written.
        """
        with open(SPORES_FILE_PATH, encoding="utf-8", newline="") as file:
            lines = file.readlines()
        for lineIndex in range(1, len(lines)):    # line 0 is the header
            row = next(csv.reader([lines[lineIndex]], delimiter=";"), [])
            if row and row[0].strip() == name:
                if occurrence == 0:
                    del lines[lineIndex]
                    break
                occurrence -= 1
        else:
            return False
        CompareSporesDialog.writeReferenceLines(lines)
        return True

    @staticmethod
    def addReferenceEntry(name, source, statistics):
        """Append a species to the reference file.

        statistics is a 5x3 array like Project.getSporeStatistics(); the
        values are written with decimal comma, NaN as empty field. All
        existing lines are kept unchanged. Raises OSError,
        UnicodeDecodeError or csv.Error if the file cannot be read or
        written.
        """
        if not os.path.exists(SPORES_FILE_PATH):
            CompareSporesDialog.createReferenceFile()
        with open(SPORES_FILE_PATH, encoding="utf-8", newline="") as file:
            lines = file.readlines()
        # Use the line ending of the file and terminate its last line
        lineEnd = "\r\n" if lines and lines[0].endswith("\r\n") else "\n"
        if lines and not lines[-1].endswith(("\n", "\r")):
            lines[-1] += lineEnd
        row = [name]
        for column in range(3):
            for statisticsRow in range(5):
                value = statistics[statisticsRow, column]
                row.append("" if np.isnan(value)
                           else "{:g}".format(value).replace(".", ","))
        row.append(source)
        lineBuffer = io.StringIO()
        csv.writer(lineBuffer, delimiter=";",
                   lineterminator=lineEnd).writerow(row)
        lines.append(lineBuffer.getvalue())
        CompareSporesDialog.writeReferenceLines(lines)

    @staticmethod
    def createReferenceFile():
        """Create the reference file with only the header line, together
        with its directory. Raises OSError if it cannot be written."""
        directory = os.path.dirname(SPORES_FILE_PATH)
        if directory:
            os.makedirs(directory, exist_ok=True)
        CompareSporesDialog.writeReferenceLines([SPORES_FILE_HEADER])

    @staticmethod
    def writeReferenceLines(lines):
        """Replace the reference file by lines in a single step, so it is
        never left truncated. Raises OSError if it cannot be written."""
        tmpFilePath = SPORES_FILE_PATH + ".tmp"
        try:
            with open(tmpFilePath, "w", encoding="utf-8",
                      newline="") as tmpFile:
                tmpFile.writelines(lines)
                tmpFile.flush()
                os.fsync(tmpFile.fileno())
            os.replace(tmpFilePath, SPORES_FILE_PATH)
        except OSError:
            if os.path.exists(tmpFilePath):
                os.remove(tmpFilePath)
            raise

    def newEntry(self):
        """Let the user enter the values of a new reference species."""
        names = [self.cbSpecies.itemText(i)
                 for i in range(1, self.cbSpecies.count())]
        dlg = SporeEntryDialog(names, self.measurementStatistics, self)
        # If saving fails, the dialog is shown again with the entered values
        while dlg.exec():
            try:
                self.addReferenceEntry(dlg.name(), dlg.source(),
                                       dlg.statistics())
            except (OSError, UnicodeDecodeError, csv.Error) as error:
                QMessageBox.critical(
                    self, "MycoSurvey",
                    self.tr("The reference data could not be saved:\n{}")
                    .format(error))
                continue
            self.cbSpecies.addItem(dlg.name())
            self.referenceStatistics.append(dlg.statistics())
            self.cbSpecies.setCurrentIndex(self.cbSpecies.count() - 1)
            break

    def deleteEntry(self):
        """Remove the selected species from the reference file after a
        confirmation."""
        index = self.cbSpecies.currentIndex()
        if index <= 0:
            return
        name = self.cbSpecies.itemText(index)
        messageBox = QMessageBox(
            QMessageBox.NoIcon, self.tr("Delete Entry"),
            self.tr("Delete the entry \"{}\" from the reference "
                    "data?").format(name),
            QMessageBox.Yes | QMessageBox.No, self)
        # The Qt translations are not loaded, so translate the texts here
        messageBox.button(QMessageBox.Yes).setText(self.tr("Yes"))
        messageBox.button(QMessageBox.No).setText(self.tr("No"))
        messageBox.setDefaultButton(QMessageBox.No)
        if messageBox.exec() != QMessageBox.Yes:
            return

        # Rows with the same name are told apart by their order
        occurrence = sum(1 for i in range(1, index)
                         if self.cbSpecies.itemText(i) == name)
        try:
            removed = self.removeReferenceEntry(name, occurrence)
        except (OSError, UnicodeDecodeError, csv.Error) as error:
            QMessageBox.critical(
                self, "MycoSurvey",
                self.tr("The reference data could not be saved:\n{}")
                .format(error))
            return
        if not removed:
            QMessageBox.critical(
                self, "MycoSurvey",
                self.tr("The entry \"{}\" was not found in the reference "
                        "data.").format(name))
            return

        # Select the empty entry first, so removing the item does not
        # change the selection while the lists differ.
        self.cbSpecies.setCurrentIndex(0)
        del self.referenceStatistics[index]
        self.cbSpecies.removeItem(index)

    def restoreSpeciesText(self):
        """Show the selected entry again if the typed text is unknown."""
        index = self.cbSpecies.findText(self.cbSpecies.currentText(),
                                        Qt.MatchFixedString)
        if index >= 0:
            self.cbSpecies.setCurrentIndex(index)
        self.cbSpecies.setEditText(
            self.cbSpecies.itemText(self.cbSpecies.currentIndex()))

    def showReference(self, index):
        """Show the reference statistics of the selected species and the
        deviation of the measurement from them (measurement - comparison,
        as usual for measurement deviations: actual - nominal).

        The difference is computed from the values rounded to one decimal
        place, so it matches the numbers shown above it; it is blank where
        one of the values is missing. Only a selected species (not the
        empty first entry) can be deleted.
        """
        self.btDeleteEntry.setEnabled(index > 0)
        if 0 <= index < len(self.referenceStatistics):
            reference = self.referenceStatistics[index]
        else:
            reference = np.full((5, 3), np.nan)
        self.setStatistics(reference, REFERENCE_ROW)
        # Adding 0.0 turns -0.0 into 0.0, which is shown without sign
        difference = np.round(np.round(self.measurementStatistics, 1)
                              - np.round(reference, 1),
                              1) + 0.0
        self.setStatistics(difference, DIFFERENCE_ROW, signed=True)
        self.colorDifference(difference)

    def colorDifference(self, difference):
        """Color the values of the difference row.

        The mean is always gray. A lower limit (min, 10 %) is green if the
        measurement is not below the reference (difference >= 0), an upper
        limit (90 %, max) if it is not above it (difference <= 0);
        otherwise the value is red.
        """
        for quantity in range(QUANTITY_COUNT):
            for statistic in range(STATISTIC_COUNT):
                value = difference[statistic, quantity]
                if np.isnan(value):
                    continue
                if statistic == MEAN_STATISTIC:
                    color = NEUTRAL_TEXT_COLOR
                else:
                    if statistic in LOWER_STATISTICS:
                        inside = value >= 0
                    else:
                        inside = value <= 0
                    color = INSIDE_TEXT_COLOR if inside else OUTSIDE_TEXT_COLOR
                item = self.statisticsTable.item(
                    DIFFERENCE_ROW,
                    FIRST_VALUE_COLUMN + quantity * STATISTIC_COUNT
                    + statistic)
                item.setForeground(QBrush(QColor(color)))

    @staticmethod
    def headerItem(text):
        """Return a centered table item looking like a header section."""
        item = QTableWidgetItem(text)
        item.setTextAlignment(Qt.AlignCenter)
        item.setBackground(QBrush(QColor(HEADER_COLOR)))
        item.setForeground(QBrush(QColor(HEADER_TEXT_COLOR)))
        return item

    def setStatistics(self, statistics, row, signed=False):
        """Show a 5x3 statistics array in one table row.

        row is MEASUREMENT_ROW, REFERENCE_ROW or DIFFERENCE_ROW; the values
        are arranged as L1..L5, W1..W5, Q1..Q5 right of the label column.
        NaN values are left blank. With signed, positive values get a plus
        sign (zero is shown without sign).
        """
        for quantity in range(QUANTITY_COUNT):
            for statistic in range(STATISTIC_COUNT):
                item = QTableWidgetItem()
                value = statistics[statistic, quantity]
                if np.isnan(value):
                    strItem = ""
                elif signed and round(value, 1) > 0:
                    strItem = "{:+.1f}".format(value)
                else:
                    strItem = "{:.1f}".format(value)
                item.setText(strItem)
                item.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
                self.statisticsTable.setItem(
                    row,
                    FIRST_VALUE_COLUMN + quantity * STATISTIC_COUNT
                    + statistic,
                    item)
