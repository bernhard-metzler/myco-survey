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

"""MycoSurvey main window, measurement data model and program entry point."""

import json
import os
import sys
import time
import webbrowser
from pathlib import Path

import numpy as np
from PyQt5.QtCore import Qt, QSize, QTranslator, QLocale, QLibraryInfo
from PyQt5.QtGui import QImage, QPixmap, QIcon, QPainter
from PyQt5.QtWidgets import (QMessageBox, QMainWindow, QWidget, QMenu,
                             QAction, QHBoxLayout, QToolBar,
                             QSplitter, QSplashScreen,
                             QDialogButtonBox, QTabWidget, QApplication)

from ui.GraphicsView import GraphicsView
from ui.MeasurementPanel import MeasurementPanel
from ui.CalibrationPanel import CalibrationPanel
from ui.NewProjectDialog import NewProjectDialog
from ui.SettingsDialog import SettingsDialog
from ui.AboutDialog import AboutDialog
from ui.DiagramDialog import DiagramDialog
from ui.CompareSpores import CompareSporesDialog
from ui import FileDialog

VERSION = "1.3"
SETTINGS_FILE_PATH = "MycoSurvey.cfg"
CALIBRATIONS_FILE_PATH = "MycoSurvey.cal"

MEASUREMENT_TYPE_SPORE: int = 1
MEASUREMENT_TYPE_LENGTH: int = 2
MIN_STATISTICS_COUNT: int = 3
# Language of the source code strings; other languages need lang/lang_<xx>.qm
SOURCE_LANGUAGE = "en"
# User manual for each language, in the help directory
MANUAL_FILE_NAMES = {"en": "Manual-EN-V1.3.pdf",
                     "de": "Anleitung-DE-V1.3.pdf"}


def defaultLanguage():
    """Return the language used when the settings do not contain one."""
    if QLocale.system().language() == QLocale.German:
        return "de"
    return SOURCE_LANGUAGE


def installTranslation(language):
    """Install the translation for language in the application.

    Must be called before the first widget is created, because the texts
    are translated when the widgets are built. Also installs Qt's own
    texts, e.g. of the file dialog or the standard buttons. Returns the
    translators, which have to be kept alive as long as the translation is
    used.
    """
    translator = QTranslator()
    qtTranslator = QTranslator()
    if language != SOURCE_LANGUAGE:
        if translator.load("lang/lang_" + language):
            QApplication.instance().installTranslator(translator)
        if qtTranslator.load(
                "qtbase_" + language,
                QLibraryInfo.location(QLibraryInfo.TranslationsPath)):
            QApplication.instance().installTranslator(qtTranslator)
    return translator, qtTranslator


def writeFileAtomic(filePath, text):
    """Write text to filePath without ever leaving a truncated file.

    The text is first written to a temporary file in the same directory,
    which then replaces the target file in a single step.
    """
    tmpFilePath = filePath + ".tmp"
    try:
        with open(tmpFilePath, "w") as tmpFile:
            tmpFile.write(text)
            tmpFile.flush()
            os.fsync(tmpFile.fileno())
        os.replace(tmpFilePath, filePath)
    except OSError:
        if os.path.exists(tmpFilePath):
            os.remove(tmpFilePath)
        raise


class Measurement:
    """A single spore or length measurement on one of the project images."""

    def __init__(self):
        self.type = None
        self.length = None
        self.width = None
        self.ratio = None
        self.imageIndex = None
        self.scenePoints = None
        self.sceneItems = None

    def setSporeMeasurement(self, length, width, imageIndex, scenePoints,
                            sceneItems):
        """Store a spore measurement; the longer axis becomes the length."""
        self.type = MEASUREMENT_TYPE_SPORE
        self.imageIndex = imageIndex
        if length > width:
            self.length = length
            self.width = width
            self.scenePoints = [[scenePoints[0].x(), scenePoints[0].y()],
                                [scenePoints[1].x(), scenePoints[1].y()],
                                [scenePoints[2].x(), scenePoints[2].y()],
                                [scenePoints[3].x(), scenePoints[3].y()]]
        else:
            self.length = width
            self.width = length
            self.scenePoints = [[scenePoints[2].x(), scenePoints[2].y()],
                                [scenePoints[3].x(), scenePoints[3].y()],
                                [scenePoints[0].x(), scenePoints[0].y()],
                                [scenePoints[1].x(), scenePoints[1].y()]]
        self.ratio = self.length / self.width
        self.sceneItems = sceneItems.copy()

    def setLengthMeasurement(self, length, imageIndex, scenePoints,
                             sceneItems):
        """Store a length measurement."""
        self.type = MEASUREMENT_TYPE_LENGTH
        self.imageIndex = imageIndex
        self.length = length
        self.scenePoints = [[scenePoints[0].x(), scenePoints[0].y()],
                            [scenePoints[1].x(), scenePoints[1].y()]]
        self.sceneItems = sceneItems.copy()

    def getValues(self):
        """Return (length, width, ratio) for spores, else the length."""
        if self.type == MEASUREMENT_TYPE_SPORE:
            return self.length, self.width, self.ratio
        else:
            return self.length

    def getData(self):
        """Return the measurement as a dict for the project file."""
        data = {}
        if self.type == MEASUREMENT_TYPE_SPORE:
            data["Type"] = "Spore"
            data["Length"] = self.length
            data["Width"] = self.width
            data["Ratio"] = self.ratio
        elif self.type == MEASUREMENT_TYPE_LENGTH:
            data["Type"] = "Length"
            data["Length"] = self.length
        data["ImageIndex"] = self.imageIndex
        data["ScenePoints"] = []
        for scenePoint in self.scenePoints:
            dataScenePoint = {"X": scenePoint[0], "Y": scenePoint[1]}
            data["ScenePoints"].append(dataScenePoint)
        return data


class MeasurementProject:
    """Images, calibration and measurements of one project."""

    def __init__(self, calibrationName, calibrationScale):
        self.imageFileNames = []
        self.calibrationName = calibrationName
        self.calibrationScale = calibrationScale
        self.sporeMeasurements = []
        self.lengthMeasurements = []

    def addImage(self, imageFileName):
        self.imageFileNames.append(imageFileName)

    def addSporeMeasurement(self, length, width, imageIndex, scenePoints,
                            sceneItems):
        """Add a spore measurement and return (length, width, ratio)."""
        sporeMeasurement = Measurement()
        sporeMeasurement.setSporeMeasurement(length, width, imageIndex,
                                             scenePoints, sceneItems)
        self.sporeMeasurements.append(sporeMeasurement)
        return sporeMeasurement.getValues()

    def addLengthMeasurement(self, length, imageIndex, scenePoints,
                             sceneItems):
        """Add a length measurement and return its length."""
        lengthMeasurement = Measurement()
        lengthMeasurement.setLengthMeasurement(length, imageIndex,
                                               scenePoints, sceneItems)
        self.lengthMeasurements.append(lengthMeasurement)
        return lengthMeasurement.getValues()

    def getSporeData(self):
        """Return an (n, 3) array with length, width and ratio."""
        sporeCount = len(self.sporeMeasurements)
        sporeData = np.zeros((sporeCount, 3))
        for index, measurement in enumerate(self.sporeMeasurements):
            sporeData[index, 0] = measurement.length
            sporeData[index, 1] = measurement.width
            sporeData[index, 2] = measurement.ratio
        return sporeData

    def getLengthData(self):
        """Return an (n, 1) array with the lengths."""
        lengthCount = len(self.lengthMeasurements)
        lengthData = np.zeros((lengthCount, 1))
        for index, measurement in enumerate(self.lengthMeasurements):
            lengthData[index, 0] = measurement.length
        return lengthData

    def getSporeStatistics(self):
        """Return the spore statistics and the number of measurements.

        The statistics array has the rows min, 10th percentile, mean,
        90th percentile and max, and one column each for length, width
        and ratio. With fewer than three measurements it contains NaN.
        """
        measurementCount = len(self.sporeMeasurements)
        if measurementCount < MIN_STATISTICS_COUNT:
            statistics = np.nan * np.ones((5, 3))
        else:
            statistics = np.zeros((5, 3))
            sporeData = self.getSporeData()
            statistics[0, :] = np.min(sporeData, 0)
            statistics[1, :] = np.percentile(sporeData, np.array([10]), 0)
            statistics[2, :] = np.mean(sporeData, 0)
            statistics[3, :] = np.percentile(sporeData, np.array([90]), 0)
            statistics[4, :] = np.max(sporeData, 0)
        return statistics, measurementCount

    def getLengthStatistics(self):
        """Return the length statistics and the number of measurements.

        Same layout as getSporeStatistics(), with a single column.
        """
        measurementCount = len(self.lengthMeasurements)
        if measurementCount < MIN_STATISTICS_COUNT:
            statistics = np.nan * np.ones((5, 1))
        else:
            statistics = np.zeros((5, 1))
            lengthData = self.getLengthData()
            statistics[0, :] = np.min(lengthData, 0)
            statistics[1, :] = np.percentile(lengthData, np.array([10]), 0)
            statistics[2, :] = np.mean(lengthData, 0)
            statistics[3, :] = np.percentile(lengthData, np.array([90]), 0)
            statistics[4, :] = np.max(lengthData, 0)
        return statistics, measurementCount

    def hasSporeMeasurements(self):
        return bool(self.sporeMeasurements)

    def hasSporeStatistics(self):
        """True if there are enough spore measurements for statistics."""
        return len(self.sporeMeasurements) >= MIN_STATISTICS_COUNT

    def hasLengthMeasurements(self):
        return bool(self.lengthMeasurements)

    def deleteSporeMeasurement(self):
        """Delete the last spore measurement.

        Returns its image index and scene items so they can be removed
        from the view.
        """
        imageIndex = self.sporeMeasurements[-1].imageIndex
        sceneItems = self.sporeMeasurements[-1].sceneItems
        del self.sporeMeasurements[-1]
        return imageIndex, sceneItems

    def deleteLengthMeasurement(self):
        """Delete the last length measurement.

        Returns its image index and scene items so they can be removed
        from the view.
        """
        imageIndex = self.lengthMeasurements[-1].imageIndex
        sceneItems = self.lengthMeasurements[-1].sceneItems
        del self.lengthMeasurements[-1]
        return imageIndex, sceneItems


class MycoSurvey(QMainWindow):
    """Main window with measurement/calibration panel and image tabs."""

    def __init__(self):
        super().__init__()

        self.project = None
        self.calibrationData = []
        self.settingsData = None

        # The settings contain the language and are therefore loaded
        # before any translated text is created.
        try:
            self.loadSettingsData()
        except (OSError, ValueError):
            self.settingsData = {"Version": VERSION,
                                 "Language": defaultLanguage(),
                                 "ProjectsDirectory": "",
                                 "LineColor": "#241f31", "LineSize": 3,
                                 "FontColor": "#000000", "FontSize": 12,
                                 "SporeFormula": "Normal"}
            self.saveSettingsData()
        self.settingsData.setdefault("Language", defaultLanguage())
        # Language of this session; a changed setting applies after restart
        self.language = self.settingsData["Language"]
        self.translators = installTranslation(self.language)

        self.newProjectAct = QAction()
        self.openProjectAct = QAction()
        self.saveProjectAct = QAction()
        self.closeProjectAct = QAction()
        self.exportImageAct = QAction()
        self.exportDataAct = QAction()
        self.calibrationAct = QAction()
        self.settingsAct = QAction()
        self.exitAct = QAction()
        self.aboutAct = QAction()
        self.manualAct = QAction()
        self.addLengthMeasurementAct = QAction()
        self.addSporeMeasurementAct = QAction()
        self.deleteLengthMeasurementAct = QAction()
        self.deleteSporeMeasurementAct = QAction()
        self.calibrationMeasurementAct = QAction()
        self.zoomInAct = QAction()
        self.zoomOutAct = QAction()
        self.zoomFitAct = QAction()
        self.sporeMeasurementToolbar = QToolBar()
        self.lengthMeasurementToolbar = QToolBar()
        self.calibrationToolbar = QToolBar()
        self.hideMeasurementsAct = QAction()
        self.hideScaleBarAct = QAction()
        self.fileMenu = QMenu()
        self.exportMenu = QMenu()
        self.helpMenu = QMenu()
        self.graphicsTab = QTabWidget(self)
        self.graphicsViews = []
        self.measurementPanel = MeasurementPanel(self)
        self.calibrationPanel = CalibrationPanel(self)
        self.calibrationPanel.hide()

        mainWidget = QWidget()
        self.setCentralWidget(mainWidget)
        mainLayout = QHBoxLayout()
        mainLayout.setContentsMargins(0, 0, 0, 0)
        self.mainView = QSplitter(Qt.Horizontal)
        self.mainView.addWidget(self.measurementPanel)
        self.mainView.addWidget(self.calibrationPanel)
        self.mainView.addWidget(self.graphicsTab)
        self.mainView.setSizes([100, 100, 300])
        mainLayout.addWidget(self.mainView)
        mainWidget.setLayout(mainLayout)

        self.createActions()
        self.createMenus()
        self.createToolbars()
        self.setSporeMeasurementMode()
        self.setWindowTitle("MycoSurvey")
        self.resize(1000, 600)

        self.calibrationPanel.edName.textChanged.connect(
            self.updateCalibrationComputation)
        self.calibrationPanel.edObjectDistance.textChanged.connect(
            self.updateCalibrationObjectDistance)
        self.calibrationPanel.btSave.pressed.connect(self.saveCalibration)
        self.calibrationPanel.btCancel.pressed.connect(self.cancelCalibration)
        self.calibrationPanel.btAdd.pressed.connect(self.addCalibration)
        self.calibrationPanel.btDelete.pressed.connect(self.deleteCalibration)
        self.measurementPanel.sporePage.btCopyFormula.pressed.connect(
            self.copyFormula)
        self.measurementPanel.sporePage.btShowDiagram.clicked.connect(
            self.showDiagram)
        self.measurementPanel.sporePage.btCompareSpores.clicked.connect(
            self.compareSpores)
        self.measurementPanel.currentChanged.connect(
            self.changeMeasurementMode)
        self.graphicsTab.currentChanged.connect(self.cancelMeasurements)
        # Initial state without project (e.g. formula and diagram buttons)
        self.updateActions()

        try:
            self.loadCalibrationData()
            self.calibrationPanel.updateTable()
        except OSError:
            pass
        except ValueError:
            # Keep the damaged file, so that the next save does not
            # overwrite calibrations which might still be recoverable.
            backupFilePath = CALIBRATIONS_FILE_PATH + ".bak"
            os.replace(CALIBRATIONS_FILE_PATH, backupFilePath)
            self.calibrationData = []
            QMessageBox.critical(
                self, "MycoSurvey",
                self.tr("Error: The calibration file is damaged. "
                        "It has been renamed to %s.") % backupFilePath)

    def setCalibrationMode(self):
        self.measurementPanel.hide()
        self.calibrationPanel.show()
        self.sporeMeasurementToolbar.hide()
        self.lengthMeasurementToolbar.hide()
        self.calibrationToolbar.show()

    def setSporeMeasurementMode(self):
        self.measurementPanel.show()
        self.calibrationPanel.hide()
        self.sporeMeasurementToolbar.show()
        self.lengthMeasurementToolbar.hide()
        self.calibrationToolbar.hide()

    def setLengthMeasurementMode(self):
        self.measurementPanel.show()
        self.calibrationPanel.hide()
        self.sporeMeasurementToolbar.hide()
        self.lengthMeasurementToolbar.show()
        self.calibrationToolbar.hide()

    def changeMeasurementMode(self):
        """Switch the mode to match the selected measurement tab."""
        self.cancelMeasurements()
        index = self.measurementPanel.currentIndex()
        if index == 0:
            self.setSporeMeasurementMode()
        else:
            self.setLengthMeasurementMode()

    def cancelMeasurements(self):
        """Discard started measurements, e.g. when switching tabs."""
        for graphicsView in self.graphicsViews:
            graphicsView.cancelMeasurement()

    def updateCalibrationImageDistance(self, imageDistance):
        """Take over the pixel distance measured in the calibration image."""
        strImageDistance = "{:.0f}".format(imageDistance)
        self.calibrationPanel.edImageDistance.setText(strImageDistance)
        self.updateCalibrationComputation()

    def updateCalibrationObjectDistance(self):
        if self.calibrationPanel.edImageDistance.text() == "":
            return
        self.updateCalibrationComputation()

    def updateCalibrationComputation(self):
        """Recompute the scale and enable saving if the input is valid."""
        strImageDistance = self.calibrationPanel.edImageDistance.text()
        strObjectDistance = self.calibrationPanel.edObjectDistance.text()
        # Fields may be empty (e.g. no calibration image measured yet or
        # the object distance was deleted), so check before converting.
        if strImageDistance == "" or strObjectDistance == "":
            self.calibrationPanel.edScale.setText("")
            self.calibrationPanel.btSave.setEnabled(False)
        else:
            imageDistance = int(strImageDistance)
            objectDistance = int(strObjectDistance)
            if imageDistance == 0 or objectDistance == 0:
                self.calibrationPanel.edScale.setText("")
                self.calibrationPanel.btSave.setEnabled(False)
            else:
                scale = imageDistance / objectDistance
                strScale = "{:.3f}".format(scale)
                self.calibrationPanel.edScale.setText(strScale)
                self.calibrationPanel.btSave.setEnabled(True)
        if self.calibrationPanel.edName.text() == "":
            self.calibrationPanel.btSave.setEnabled(False)

    def addCalibration(self):
        """Ask for a calibration image and show it for measuring."""
        self.calibrationPanel.calibrationWidget.setVisible(True)
        self.calibrationPanel.btAdd.setVisible(False)
        self.calibrationPanel.btDelete.setVisible(False)
        self.calibrationPanel.btSave.setVisible(True)
        self.calibrationPanel.btCancel.setVisible(True)
        imageFileName, _ = FileDialog.getOpenFileName(
            self, self.tr("Select Image"), "",
            self.tr("Images (*.jpeg *.JPEG *.jpg *.JPG *.bmp *.BMP)"))
        if not imageFileName:
            self.cancelCalibration()
            return
        image = QImage(imageFileName)
        if image.isNull():
            QMessageBox.information(
                self, "MycoSurvey",
                self.tr("Error: Cannot open file: %s") % imageFileName)
            self.cancelCalibration()
            return
        graphicsView = GraphicsView(self)
        graphicsView.setPixmap(QPixmap.fromImage(image))
        self.graphicsViews.append(graphicsView)
        tabTitle, _ = os.path.splitext(os.path.basename(imageFileName))
        self.graphicsTab.addTab(graphicsView, tabTitle)
        self.calibrationMeasurementAct.setEnabled(True)
        self.updateZoomActions()

    def deleteCalibration(self):
        selectedIndexes = (
            self.calibrationPanel.calibrationTable.selectedIndexes())
        index = selectedIndexes[0].row()
        del self.calibrationData[index]
        self.saveCalibrationData()
        self.calibrationPanel.updateTable()

    def saveCalibration(self):
        imageSize = self.graphicsViews[0].pixmapItem.pixmap().size()
        calibration = {"Name": self.calibrationPanel.edName.text(),
                       "Scale": float(self.calibrationPanel.edScale.text()),
                       "ImageWidth": imageSize.width(),
                       "ImageHeight": imageSize.height()}
        self.calibrationData.append(calibration)
        self.saveCalibrationData()
        self.calibrationPanel.updateTable()
        self.cancelCalibration()

    def loadCalibrationData(self):
        with open(CALIBRATIONS_FILE_PATH) as calibrationsFile:
            self.calibrationData = json.load(calibrationsFile)

    def saveCalibrationData(self):
        jsonString = json.dumps(self.calibrationData, indent=4)
        writeFileAtomic(CALIBRATIONS_FILE_PATH, jsonString)

    def cancelCalibration(self):
        """Leave the calibration editing and discard the image."""
        self.calibrationPanel.calibrationWidget.setVisible(False)
        self.calibrationPanel.btAdd.setVisible(True)
        self.calibrationPanel.btDelete.setVisible(True)
        self.calibrationPanel.btSave.setVisible(False)
        self.calibrationPanel.btCancel.setVisible(False)
        self.calibrationMeasurementAct.setEnabled(False)
        for graphicsView in self.graphicsViews:
            graphicsView.resetScene()
        self.graphicsViews = []
        self.graphicsTab.clear()
        self.updateZoomActions()

    def setOpenProjectMode(self, mode):
        """Enable the actions for an open (True) or no (False) project."""
        self.newProjectAct.setEnabled(not mode)
        self.openProjectAct.setEnabled(not mode)
        self.saveProjectAct.setEnabled(mode)
        self.exportMenu.setEnabled(mode)
        self.closeProjectAct.setEnabled(mode)
        self.calibrationAct.setEnabled(not mode)

    def newProject(self):
        """Create a project from the images selected in a dialog."""
        self.setSporeMeasurementMode()
        if not self.calibrationData:
            QMessageBox.information(
                self, "MycoSurvey",
                self.tr("No calibration data found!\n"
                        "Please perform a calibration before creating "
                        "a new project."))
            return
        dlg = NewProjectDialog(self, self.settingsData["ProjectsDirectory"])
        dlg.btOkCancel.button(QDialogButtonBox.Ok).setText(self.tr("Ok"))
        dlg.btOkCancel.button(QDialogButtonBox.Cancel).setText(
            self.tr("Cancel"))
        if dlg.exec():
            calibrationName = dlg.cbCalibration.currentText()
            calibrationScale = dlg.cbCalibration.currentData()["Scale"]
            calibrationImageWidth = (
                dlg.cbCalibration.currentData()["ImageWidth"])
            calibrationImageHeight = (
                dlg.cbCalibration.currentData()["ImageHeight"])
            self.project = MeasurementProject(calibrationName,
                                              calibrationScale)
            fileCount = dlg.lwImageFiles.count()
            for fileIndex in range(fileCount):
                imageFileName = dlg.lwImageFiles.item(fileIndex).toolTip()
                self.project.addImage(imageFileName)
                image = QImage(imageFileName)
                if image.isNull():
                    QMessageBox.critical(
                        self, "MycoSurvey",
                        self.tr("Error: Cannot open file: %s")
                        % imageFileName)
                    self.closeProject()
                    return
                if (image.width() != calibrationImageWidth
                        or image.height() != calibrationImageHeight):
                    QMessageBox.critical(
                        self, "MycoSurvey",
                        self.tr("Error: Mismatch of image dimensions "
                                "with dimensions of  calibration image."))
                    self.closeProject()
                    return
                graphicsView = GraphicsView(self)
                graphicsView.setPixmap(QPixmap.fromImage(image))
                graphicsView.addScaleBar()
                self.graphicsViews.append(graphicsView)
                tabTitle, _ = os.path.splitext(
                    os.path.basename(imageFileName))
                self.graphicsTab.addTab(graphicsView, tabTitle)
            self.updateActions()
            self.setOpenProjectMode(True)

    def closeProject(self):
        self.project = None
        self.setSporeMeasurementMode()
        for graphicsView in self.graphicsViews:
            graphicsView.resetScene()
        self.graphicsTab.clear()
        self.measurementPanel.resetPanel()
        self.graphicsViews = []
        self.updateActions()
        self.setOpenProjectMode(False)

    def openProject(self):
        """Load a project file and redraw its measurements."""
        self.setSporeMeasurementMode()
        fileName, _ = FileDialog.getOpenFileName(
            self, self.tr("Open Project"),
            self.settingsData["ProjectsDirectory"],
            self.tr("MycoSurvey Project (*.mpj)"))
        if not fileName:
            return
        try:
            with open(fileName) as projectFile:
                projectData = json.load(projectFile)
            imageFileNames = projectData["ImageFiles"]
            calibrationName = projectData["CalibrationName"]
            calibrationScale = projectData["CalibrationScale"]
            measurements = projectData["Measurements"]
        except (OSError, ValueError, KeyError, TypeError):
            QMessageBox.critical(
                self, "MycoSurvey",
                self.tr("Error: Cannot open file: %s") % fileName)
            return

        self.project = MeasurementProject(calibrationName, calibrationScale)
        try:
            for imageFileName in imageFileNames:
                self.project.addImage(imageFileName)
                image = QImage(imageFileName)
                if image.isNull():
                    QMessageBox.critical(
                        self, "MycoSurvey",
                        self.tr("Error: Cannot open file: %s")
                        % imageFileName)
                    self.closeProject()
                    return
                graphicsView = GraphicsView(self)
                graphicsView.setPixmap(QPixmap.fromImage(image))
                graphicsView.addScaleBar()
                self.graphicsViews.append(graphicsView)
                tabTitle, _ = os.path.splitext(
                    os.path.basename(imageFileName))
                self.graphicsTab.addTab(graphicsView, tabTitle)
            for measurement in measurements:
                imageIndex = measurement["ImageIndex"]
                scenePoints = measurement["ScenePoints"]
                if measurement["Type"] == "Spore":
                    self.graphicsViews[imageIndex].importSporeMeasurement(
                        scenePoints)
                elif measurement["Type"] == "Length":
                    self.graphicsViews[imageIndex].importLengthMeasurement(
                        scenePoints)
        except (KeyError, IndexError, TypeError, ValueError,
                ZeroDivisionError):
            # Invalid content in an otherwise readable project file
            QMessageBox.critical(
                self, "MycoSurvey",
                self.tr("Error: Cannot open file: %s") % fileName)
            self.closeProject()
            return
        self.updateActions()
        self.setOpenProjectMode(True)

    def saveProject(self):
        """Save the project as JSON file (extension .mpj)."""
        fileName, _ = FileDialog.getSaveFileName(
            self, self.tr("Save Project"),
            self.settingsData["ProjectsDirectory"],
            self.tr("MycoSurvey Project (*.mpj)"))
        if not fileName:
            return
        try:
            _, fileExtension = os.path.splitext(fileName)
            if fileExtension == "":
                fileName += ".mpj"
            projectData = {"ImageFiles": self.project.imageFileNames,
                           "CalibrationName": self.project.calibrationName,
                           "CalibrationScale": self.project.calibrationScale,
                           "Measurements": []}
            for measurement in self.project.sporeMeasurements:
                projectData["Measurements"].append(measurement.getData())
            for measurement in self.project.lengthMeasurements:
                projectData["Measurements"].append(measurement.getData())
            jsonString = json.dumps(projectData, indent=4)
            writeFileAtomic(fileName, jsonString)
        except IOError:
            QMessageBox.critical(self, "MycoSurvey",
                                 self.tr("Error: Cannot save project."))
            return

    def exportImage(self):
        """Export the current image with its measurements as JPEG."""
        fileName, _ = FileDialog.getSaveFileName(
            self, self.tr("Export Image"),
            self.settingsData["ProjectsDirectory"],
            self.tr("Images (*.jpeg *.jpg *.JPEG *.JPG)"))
        if not fileName:
            return
        try:
            _, fileExtension = os.path.splitext(fileName)
            if fileExtension == "":
                fileName += ".jpg"
            imageIndex = self.graphicsTab.currentIndex()
            scene = self.graphicsViews[imageIndex].scene
            scene.clearSelection()
            scene.setSceneRect(scene.itemsBoundingRect())
            image = QImage(scene.sceneRect().size().toSize(),
                           QImage.Format_RGB16)
            image.fill(Qt.transparent)
            painter = QPainter(image)
            painter.setRenderHint(QPainter.Antialiasing)
            scene.render(painter)
            painter.end()
            image.save(fileName, format="jpg", quality=90)
        except IOError:
            QMessageBox.critical(self, "MycoSurvey",
                                 self.tr("Error: Cannot export image."))
            return

    def exportData(self):
        """Export all measurements and statistics as CSV file."""
        fileName, _ = FileDialog.getSaveFileName(
            self, self.tr("Export Data"),
            self.settingsData["ProjectsDirectory"],
            self.tr("Text File (*.csv)"))
        if not fileName:
            return
        try:
            _, fileExtension = os.path.splitext(fileName)
            if fileExtension == "":
                fileName += ".csv"
            statisticsLabels = [self.tr("Min"), "10% <", self.tr("Mean"),
                                "10% >", self.tr("Max")]
            with open(fileName, "w") as dataFile:
                data = self.project.getSporeData()
                statistics, measurementCount = (
                    self.project.getSporeStatistics())
                if measurementCount > 0:
                    dataFile.write(self.tr("Index; Length; Width; Q\n"))
                    for idx in range(measurementCount):
                        text = "{}; {:.1f}; {:.1f}; {:.1f}\n".format(
                            idx + 1, data[idx, 0], data[idx, 1],
                            data[idx, 2])
                        dataFile.write(text)
                if measurementCount > 2:
                    dataFile.write("\n")
                    for idx in range(5):
                        text = "{}; {:.1f}; {:.1f}; {:.1f} \n".format(
                            statisticsLabels[idx], statistics[idx, 0],
                            statistics[idx, 1], statistics[idx, 2])
                        dataFile.write(text)
                data = self.project.getLengthData()
                statistics, measurementCount = (
                    self.project.getLengthStatistics())
                if measurementCount > 0:
                    dataFile.write("\n")
                    dataFile.write(self.tr("Index; Length\n"))
                    for idx in range(measurementCount):
                        text = "{}; {:.1f}\n".format(idx + 1, data[idx, 0])
                        dataFile.write(text)
                if measurementCount > 2:
                    dataFile.write("\n")
                    for idx in range(5):
                        text = "{}; {:.1f}\n".format(statisticsLabels[idx],
                                                     statistics[idx, 0])
                        dataFile.write(text)
        except IOError:
            QMessageBox.critical(self, "MycoSurvey",
                                 self.tr("Error: Cannot export data."))
            return

    def addSporeMeasurement(self, length, width, scenePoints, sceneItems):
        """Add a finished spore measurement of the current image."""
        imageIndex = self.graphicsTab.currentIndex()
        length, width, ratio = self.project.addSporeMeasurement(
            length, width, imageIndex, scenePoints, sceneItems)
        statistics, _ = self.project.getSporeStatistics()
        self.measurementPanel.sporePage.addMeasurement(length, width, ratio)
        self.measurementPanel.sporePage.updateStatistics(statistics)

    def addLengthMeasurement(self, length, scenePoints, sceneItems):
        """Add a finished length measurement of the current image."""
        imageIndex = self.graphicsTab.currentIndex()
        length = self.project.addLengthMeasurement(
            length, imageIndex, scenePoints, sceneItems)
        statistics, _ = self.project.getLengthStatistics()
        self.measurementPanel.lengthPage.addMeasurement(length)
        self.measurementPanel.lengthPage.updateStatistics(statistics)

    def deleteSporeMeasurement(self):
        """Delete the last spore measurement."""
        imageIndex, sceneItems = self.project.deleteSporeMeasurement()
        self.graphicsViews[imageIndex].deleteMeasurement(sceneItems)
        statistics, _ = self.project.getSporeStatistics()
        self.measurementPanel.sporePage.removeMeasurement()
        self.measurementPanel.sporePage.updateStatistics(statistics)
        self.updateActions()

    def deleteLengthMeasurement(self):
        """Delete the last length measurement."""
        imageIndex, sceneItems = self.project.deleteLengthMeasurement()
        self.graphicsViews[imageIndex].deleteMeasurement(sceneItems)
        statistics, _ = self.project.getLengthStatistics()
        self.measurementPanel.lengthPage.removeMeasurement()
        self.measurementPanel.lengthPage.updateStatistics(statistics)
        self.updateActions()

    def copyFormula(self):
        """Copy the spore formula in the configured format to clipboard."""
        statistics, measurementCount = self.project.getSporeStatistics()
        strFormula = ""
        if self.settingsData["SporeFormula"] == "Simple":
            strFormula = "{:.1f} x {:.1f}  Q = {:.1f}  N = {:d}".format(
                statistics[2, 0], statistics[2, 1], statistics[2, 2],
                measurementCount)
        elif self.settingsData["SporeFormula"] == "Normal":
            strFormula = ("[{:.1f}-{:.1f}] x [{:.1f}-{:.1f}]  "
                          "Q = [{:.1f}-{:.1f}]  N = {:d}").format(
                statistics[1, 0], statistics[3, 0],
                statistics[1, 1], statistics[3, 1],
                statistics[1, 2], statistics[3, 2],
                measurementCount)
        elif self.settingsData["SporeFormula"] == "Extended":
            strFormula = ("[({:.1f}) {:.1f}-{:.1f}-{:.1f} ({:.1f})] x "
                          "[({:.1f}) {:.1f}-{:.1f}-{:.1f} ({:.1f})]  "
                          "Q = [({:.1f}) {:.1f}-{:.1f}-{:.1f} ({:.1f})]  "
                          "N = {:d}").format(
                statistics[0, 0], statistics[1, 0], statistics[2, 0],
                statistics[3, 0], statistics[4, 0],
                statistics[0, 1], statistics[1, 1], statistics[2, 1],
                statistics[3, 1], statistics[4, 1],
                statistics[0, 2], statistics[1, 2], statistics[2, 2],
                statistics[3, 2], statistics[4, 2],
                measurementCount)
        clipboard = QApplication.clipboard()
        clipboard.clear(mode=clipboard.Clipboard)
        clipboard.setText(strFormula, mode=clipboard.Clipboard)

    def showDiagram(self):
        """Show the spore measurements as scatter plot."""
        if not self.project:
            return
        statistics, _ = self.project.getSporeStatistics()
        dlg = DiagramDialog(self.project.getSporeData(), statistics, self)
        dlg.exec_()

    def compareSpores(self):
        """Compare the spore measurements with reference spore sizes."""
        if not self.project:
            return
        statistics, _ = self.project.getSporeStatistics()
        dlg = CompareSporesDialog(statistics, self)
        dlg.exec_()

    def toggleMeasurements(self):
        """Show or hide all measurements according to the view action."""
        hide = self.hideMeasurementsAct.isChecked()
        for graphicsView in self.graphicsViews:
            graphicsView.hideMeasurements(hide)
        self.addLengthMeasurementAct.setEnabled(not hide)
        self.addSporeMeasurementAct.setEnabled(not hide)
        self.deleteLengthMeasurementAct.setEnabled(
            not hide and self.project.hasLengthMeasurements())
        self.deleteSporeMeasurementAct.setEnabled(
            not hide and self.project.hasSporeMeasurements())

    def toggleScaleBar(self):
        for graphicsView in self.graphicsViews:
            graphicsView.hideScaleBar(self.hideScaleBarAct.isChecked())

    def settings(self):
        """Show the settings dialog and apply and save the changes."""
        dlg = SettingsDialog()
        dlg.btSaveCancel.button(QDialogButtonBox.Save).setText(
            self.tr("Save"))
        dlg.btSaveCancel.button(QDialogButtonBox.Cancel).setText(
            self.tr("Cancel"))
        dlg.cbLanguage.setCurrentIndex(
            dlg.cbLanguage.findData(self.settingsData["Language"]))
        dlg.edProjectsDirectory.setText(self.settingsData["ProjectsDirectory"])
        dlg.btLineColor.setStyleSheet(
            "background-color: " + self.settingsData["LineColor"])
        dlg.sbLineSize.setValue(self.settingsData["LineSize"])
        dlg.btFontColor.setStyleSheet(
            "background-color: " + self.settingsData["FontColor"])
        dlg.sbFontSize.setValue(self.settingsData["FontSize"])
        dlg.cbSporeFormula.setCurrentIndex(
            dlg.cbSporeFormula.findData(self.settingsData["SporeFormula"]))
        if dlg.exec():
            try:
                oldLanguage = self.settingsData["Language"]
                self.settingsData["Language"] = dlg.cbLanguage.currentData()
                self.settingsData["ProjectsDirectory"] = (
                    dlg.edProjectsDirectory.text())
                self.settingsData["LineColor"] = (
                    dlg.btLineColor.palette().button().color().name())
                self.settingsData["LineSize"] = dlg.sbLineSize.value()
                self.settingsData["FontColor"] = (
                    dlg.btFontColor.palette().button().color().name())
                self.settingsData["FontSize"] = dlg.sbFontSize.value()
                self.settingsData["SporeFormula"] = (
                    dlg.cbSporeFormula.currentData())
                self.saveSettingsData()
                for graphicsView in self.graphicsViews:
                    graphicsView.applyNewSettings()
            except IOError:
                QMessageBox.critical(self, "MycoSurvey",
                                     self.tr("Error: Cannot save settings."))
                return
            if self.settingsData["Language"] != oldLanguage:
                QMessageBox.information(
                    self, "MycoSurvey",
                    self.tr("The new language will be used after restarting "
                            "MycoSurvey."))

    def loadSettingsData(self):
        with open(SETTINGS_FILE_PATH) as settingsFile:
            self.settingsData = json.load(settingsFile)

    def saveSettingsData(self):
        jsonString = json.dumps(self.settingsData, indent=4)
        writeFileAtomic(SETTINGS_FILE_PATH, jsonString)

    def showManual(self):
        """Open the user manual in the language of the user interface."""
        fileName = MANUAL_FILE_NAMES.get(self.language,
                                         MANUAL_FILE_NAMES[SOURCE_LANGUAGE])
        webbrowser.open_new(
            "file:///" + os.path.join(os.getcwd(), "help", fileName))

    def showAbout(self):
        dlg = AboutDialog()
        dlg.exec()

    def lengthMeasurement(self):
        index = self.graphicsTab.currentIndex()
        self.graphicsViews[index].addLengthMeasurement()

    def sporeMeasurement(self):
        index = self.graphicsTab.currentIndex()
        self.graphicsViews[index].addSporeMeasurement()

    def calibrationMeasurement(self):
        self.graphicsViews[0].calibrationMeasurement()

    def zoomIn(self):
        index = self.graphicsTab.currentIndex()
        self.graphicsViews[index].zoomIn()

    def zoomOut(self):
        index = self.graphicsTab.currentIndex()
        self.graphicsViews[index].zoomOut()

    def zoomFit(self):
        index = self.graphicsTab.currentIndex()
        self.graphicsViews[index].zoomFit()

    def createActions(self):
        self.newProjectAct.setText(self.tr("&New Project..."))
        self.newProjectAct.setParent(self)
        self.newProjectAct.triggered.connect(self.newProject)

        self.openProjectAct.setText(self.tr("&Open Project..."))
        self.openProjectAct.setParent(self)
        self.openProjectAct.triggered.connect(self.openProject)

        self.saveProjectAct.setText(self.tr("&Save Project..."))
        self.saveProjectAct.setParent(self)
        self.saveProjectAct.setEnabled(False)
        self.saveProjectAct.triggered.connect(self.saveProject)

        self.closeProjectAct.setText(self.tr("&Close Project"))
        self.closeProjectAct.setParent(self)
        self.closeProjectAct.setEnabled(False)
        self.closeProjectAct.triggered.connect(self.closeProject)

        self.exportImageAct.setText(self.tr("&Image..."))
        self.exportImageAct.setParent(self)
        self.exportImageAct.triggered.connect(self.exportImage)

        self.exportDataAct.setText(self.tr("&Data..."))
        self.exportDataAct.setParent(self)
        self.exportDataAct.triggered.connect(self.exportData)

        self.calibrationAct.setText(self.tr("C&alibration..."))
        self.calibrationAct.setParent(self)
        self.calibrationAct.triggered.connect(self.setCalibrationMode)

        self.settingsAct.setText(self.tr("Se&ttings..."))
        self.settingsAct.setParent(self)
        self.settingsAct.triggered.connect(self.settings)

        self.exitAct.setText(self.tr("E&xit"))
        self.exitAct.setParent(self)
        self.exitAct.triggered.connect(self.close)

        self.manualAct.setText(self.tr("&Manual"))
        self.manualAct.setParent(self)
        self.manualAct.triggered.connect(self.showManual)

        self.aboutAct.setText(self.tr("&About"))
        self.aboutAct.setParent(self)
        self.aboutAct.triggered.connect(self.showAbout)

        self.addLengthMeasurementAct.setIcon(
            QIcon("icons/MeasureLength.png"))
        self.addLengthMeasurementAct.setParent(self)
        self.addLengthMeasurementAct.setEnabled(False)
        self.addLengthMeasurementAct.triggered.connect(self.lengthMeasurement)

        self.addSporeMeasurementAct.setIcon(QIcon("icons/MeasureSpore.png"))
        self.addSporeMeasurementAct.setParent(self)
        self.addSporeMeasurementAct.setEnabled(False)
        self.addSporeMeasurementAct.triggered.connect(self.sporeMeasurement)

        self.deleteLengthMeasurementAct.setIcon(
            QIcon("icons/DeleteLength.png"))
        self.deleteLengthMeasurementAct.setParent(self)
        self.deleteLengthMeasurementAct.setEnabled(False)
        self.deleteLengthMeasurementAct.triggered.connect(
            self.deleteLengthMeasurement)

        self.deleteSporeMeasurementAct.setIcon(
            QIcon("icons/DeleteSpore.png"))
        self.deleteSporeMeasurementAct.setParent(self)
        self.deleteSporeMeasurementAct.setEnabled(False)
        self.deleteSporeMeasurementAct.triggered.connect(
            self.deleteSporeMeasurement)

        self.calibrationMeasurementAct.setIcon(
            QIcon("icons/MeasureScale.png"))
        self.calibrationMeasurementAct.setParent(self)
        self.calibrationMeasurementAct.setEnabled(False)
        self.calibrationMeasurementAct.triggered.connect(
            self.calibrationMeasurement)

        self.zoomInAct.setIcon(QIcon("icons/ZoomIn.png"))
        self.zoomInAct.setParent(self)
        self.zoomInAct.setEnabled(False)
        self.zoomInAct.triggered.connect(self.zoomIn)

        self.zoomOutAct.setIcon(QIcon("icons/ZoomOut.png"))
        self.zoomOutAct.setParent(self)
        self.zoomOutAct.setEnabled(False)
        self.zoomOutAct.triggered.connect(self.zoomOut)

        self.zoomFitAct.setIcon(QIcon("icons/ZoomFit.png"))
        self.zoomFitAct.setParent(self)
        self.zoomFitAct.setEnabled(False)
        self.zoomFitAct.triggered.connect(self.zoomFit)

        self.hideMeasurementsAct.setIcon(QIcon("icons/HideMeasurements.png"))
        self.hideMeasurementsAct.setParent(self)
        self.hideMeasurementsAct.setCheckable(True)
        self.hideMeasurementsAct.setEnabled(False)
        self.hideMeasurementsAct.toggled.connect(self.toggleMeasurements)

        self.hideScaleBarAct.setIcon(QIcon("icons/HideScaleBar.png"))
        self.hideScaleBarAct.setParent(self)
        self.hideScaleBarAct.setCheckable(True)
        self.hideScaleBarAct.setEnabled(False)
        self.hideScaleBarAct.toggled.connect(self.toggleScaleBar)

    def createToolbars(self):
        # Each mode has one toolbar combining its measuring, zooming and
        # (for the measurement modes) view actions.
        self.sporeMeasurementToolbar.setIconSize(QSize(48, 48))
        self.sporeMeasurementToolbar.addAction(self.addSporeMeasurementAct)
        self.sporeMeasurementToolbar.addAction(self.deleteSporeMeasurementAct)
        self.sporeMeasurementToolbar.addSeparator()
        self.sporeMeasurementToolbar.addAction(self.zoomInAct)
        self.sporeMeasurementToolbar.addAction(self.zoomOutAct)
        self.sporeMeasurementToolbar.addAction(self.zoomFitAct)
        self.sporeMeasurementToolbar.addSeparator()
        self.sporeMeasurementToolbar.addAction(self.hideMeasurementsAct)
        self.sporeMeasurementToolbar.addAction(self.hideScaleBarAct)
        self.addToolBar(Qt.RightToolBarArea, self.sporeMeasurementToolbar)

        self.lengthMeasurementToolbar.setIconSize(QSize(48, 48))
        self.lengthMeasurementToolbar.addAction(self.addLengthMeasurementAct)
        self.lengthMeasurementToolbar.addAction(
            self.deleteLengthMeasurementAct)
        self.lengthMeasurementToolbar.addSeparator()
        self.lengthMeasurementToolbar.addAction(self.zoomInAct)
        self.lengthMeasurementToolbar.addAction(self.zoomOutAct)
        self.lengthMeasurementToolbar.addAction(self.zoomFitAct)
        self.lengthMeasurementToolbar.addSeparator()
        self.lengthMeasurementToolbar.addAction(self.hideMeasurementsAct)
        self.lengthMeasurementToolbar.addAction(self.hideScaleBarAct)
        self.addToolBar(Qt.RightToolBarArea, self.lengthMeasurementToolbar)

        self.calibrationToolbar.setIconSize(QSize(48, 48))
        self.calibrationToolbar.addAction(self.calibrationMeasurementAct)
        self.calibrationToolbar.addSeparator()
        self.calibrationToolbar.addAction(self.zoomInAct)
        self.calibrationToolbar.addAction(self.zoomOutAct)
        self.calibrationToolbar.addAction(self.zoomFitAct)
        self.addToolBar(Qt.RightToolBarArea, self.calibrationToolbar)

    def createMenus(self):
        self.exportMenu.setTitle(self.tr("&Export"))
        self.exportMenu.setEnabled(False)
        self.exportMenu.addAction(self.exportImageAct)
        self.exportMenu.addAction(self.exportDataAct)

        self.fileMenu.setTitle(self.tr("&File"))
        self.fileMenu.addAction(self.newProjectAct)
        self.fileMenu.addAction(self.openProjectAct)
        self.fileMenu.addAction(self.saveProjectAct)
        self.fileMenu.addMenu(self.exportMenu)
        self.fileMenu.addAction(self.closeProjectAct)
        self.fileMenu.addSeparator()
        self.fileMenu.addAction(self.calibrationAct)
        self.fileMenu.addSeparator()
        self.fileMenu.addAction(self.settingsAct)
        self.fileMenu.addSeparator()
        self.fileMenu.addAction(self.exitAct)
        self.menuBar().addMenu(self.fileMenu)

        self.helpMenu.setTitle(self.tr("&Help"))
        self.helpMenu.addAction(self.manualAct)
        self.helpMenu.addAction(self.aboutAct)
        self.menuBar().addMenu(self.helpMenu)

    def updateActions(self):
        """Enable the measurement and view actions as appropriate."""
        if self.project:
            self.addLengthMeasurementAct.setEnabled(True)
            self.addSporeMeasurementAct.setEnabled(True)
            self.deleteLengthMeasurementAct.setEnabled(
                self.project.hasLengthMeasurements())
            self.deleteSporeMeasurementAct.setEnabled(
                self.project.hasSporeMeasurements())
            self.hideMeasurementsAct.setEnabled(True)
            self.hideScaleBarAct.setEnabled(True)
            # Formula and diagram need the statistics (10/90 % range, mean)
            hasStatistics = self.project.hasSporeStatistics()
            self.measurementPanel.sporePage.btCopyFormula.setEnabled(
                hasStatistics)
            self.measurementPanel.sporePage.btShowDiagram.setEnabled(
                hasStatistics)
            self.measurementPanel.sporePage.btCompareSpores.setEnabled(
                hasStatistics)
        else:
            self.measurementPanel.sporePage.btCopyFormula.setEnabled(False)
            self.measurementPanel.sporePage.btShowDiagram.setEnabled(False)
            self.measurementPanel.sporePage.btCompareSpores.setEnabled(False)
            self.addLengthMeasurementAct.setEnabled(False)
            self.addSporeMeasurementAct.setEnabled(False)
            self.deleteLengthMeasurementAct.setEnabled(False)
            self.deleteSporeMeasurementAct.setEnabled(False)
            self.hideMeasurementsAct.setEnabled(False)
            self.hideMeasurementsAct.setChecked(False)
            self.hideScaleBarAct.setEnabled(False)
            self.hideScaleBarAct.setChecked(False)
        self.updateZoomActions()

    def updateZoomActions(self):
        mode = bool(self.graphicsViews)
        self.zoomInAct.setEnabled(mode)
        self.zoomOutAct.setEnabled(mode)
        self.zoomFitAct.setEnabled(mode)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setWindowIcon(QIcon("icons/MycoSurvey.png"))
    app.setStyleSheet(Path("style/Myco.qss").read_text())
    mycoSurvey = MycoSurvey()
    pixmap = QPixmap("icons/Splash.png")
    if pixmap is not None:
        splash = QSplashScreen(pixmap, Qt.WindowStaysOnTopHint)
        splash.show()
        for _ in range(10):
            time.sleep(0.1)
            app.processEvents()
        splash.close()
    mycoSurvey.show()
    sys.exit(app.exec_())
