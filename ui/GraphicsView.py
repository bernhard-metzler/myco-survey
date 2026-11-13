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

"""Image view with interactive length, spore and calibration measurement."""

import math

from PyQt5.QtCore import Qt, QRectF, QPointF
from PyQt5.QtWidgets import (QApplication, QGraphicsScene, QGraphicsView,
                             QGraphicsPixmapItem, QGraphicsTextItem,
                             QGraphicsLineItem)
from PyQt5.QtGui import QPen, QColor, QCursor, QFont, QVector2D

ACTION_NONE: int = 0
ACTION_LENGTH_MEAS: int = 1
ACTION_SPORE_MEAS: int = 2
ACTION_CALIBRATION_MEAS: int = 3
LINE_LIMITER_LENGTH: int = 5


class GraphicsView(QGraphicsView):
    """Shows one image and draws measurements and the scale bar on it.

    The parent is the main window; it provides the settings, the open
    project and receives the finished measurements.
    """

    def __init__(self, parent):
        super().__init__()
        self.parent = parent
        self.scene = QGraphicsScene(0, 0, 400, 200)
        self.setScene(self.scene)
        self.pixmapItem = None
        self.aspectRatioMode = Qt.KeepAspectRatio
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.setStyleSheet("border: 0px; margin: 0px; padding: 0px;")
        self.tmpPoints = []
        self.tmpValue = 0.0
        self.tmpPointCount = 0
        self.tmpSceneItems = []
        self.action = ACTION_NONE
        self.scaleBarItems = []
        #self.setVisible(False)

    def setPixmap(self, pixmap):
        self.pixmapItem = QGraphicsPixmapItem(pixmap)
        self.scene.addItem(self.pixmapItem)
        self.setSceneRect(QRectF(pixmap.rect()))
        self.fitInView(self.sceneRect(), Qt.KeepAspectRatio)

    def resetScene(self):
        """Remove all items, including the image, from the scene."""
        for item in self.scene.items():
            self.scene.removeItem(item)
        self.pixmapItem = None

    def addLengthMeasurement(self):
        """Start an interactive length measurement (two clicks)."""
        self.action = ACTION_LENGTH_MEAS
        self.setCursor(QCursor(Qt.CrossCursor))

    def addSporeMeasurement(self):
        """Start an interactive spore measurement (four clicks)."""
        self.action = ACTION_SPORE_MEAS
        self.setCursor(QCursor(Qt.CrossCursor))

    def calibrationMeasurement(self):
        """Remove old lines and start a calibration measurement."""
        for item in self.scene.items():
            if item.type() == QGraphicsLineItem().type():
                self.scene.removeItem(item)
        self.action = ACTION_CALIBRATION_MEAS
        self.setCursor(QCursor(Qt.CrossCursor))

    def clearMeasurement(self):
        """Reset the state of the current interactive measurement."""
        self.action = ACTION_NONE
        self.tmpPoints.clear()
        self.tmpPointCount = 0
        self.tmpSceneItems.clear()
        self.setCursor(QCursor(Qt.ArrowCursor))

    def deleteMeasurement(self, sceneItems):
        for sceneItem in sceneItems:
            self.scene.removeItem(sceneItem)

    def processMeasurement(self, point1, point2):
        """Return the distance in pixels and the unit vector point1->point2."""
        vector = QVector2D(point2 - point1)
        imageDistance = vector.length()
        axisVector = vector / imageDistance
        return imageDistance, axisVector

    def importLengthMeasurement(self, points):
        """Draw a length measurement loaded from a project file."""
        point = QPointF(points[0]["X"], points[0]["Y"])
        self.tmpPoints.append(point)
        point = QPointF(points[1]["X"], points[1]["Y"])
        self.tmpPoints.append(point)
        length, sceneItems = self.drawLine(
            self.tmpPoints[0], self.tmpPoints[1], True, False)
        self.tmpSceneItems.extend(sceneItems)
        self.parent.addLengthMeasurement(
            length, self.tmpPoints, self.tmpSceneItems)
        self.clearMeasurement()
        self.parent.updateActions()

    def importSporeMeasurement(self, points):
        """Draw a spore measurement loaded from a project file."""
        point = QPointF(points[0]["X"], points[0]["Y"])
        self.tmpPoints.append(point)
        point = QPointF(points[1]["X"], points[1]["Y"])
        self.tmpPoints.append(point)
        length, sceneItems = self.drawLine(
            self.tmpPoints[0], self.tmpPoints[1], True, False)
        self.tmpSceneItems.extend(sceneItems)
        point = QPointF(points[2]["X"], points[2]["Y"])
        self.tmpPoints.append(point)
        point = QPointF(points[3]["X"], points[3]["Y"])
        self.tmpPoints.append(point)
        width, sceneItems = self.drawLine(
            self.tmpPoints[2], self.tmpPoints[3], True, False)
        self.tmpSceneItems.extend(sceneItems)
        self.parent.addSporeMeasurement(
            length, width, self.tmpPoints, self.tmpSceneItems)
        self.clearMeasurement()
        self.parent.updateActions()

    def drawLine(self, point1, point2, label=True, ortho=False):
        """Draw a measurement line with limiters at both ends.

        If label is true, the calibrated length is written next to the
        line. If ortho is true, a dashed perpendicular guide line is added
        as last scene item. Returns the calibrated length (0 without label)
        and the list of created scene items.
        """
        sceneItems = []
        objectDistance = 0
        imageDistance, vector = self.processMeasurement(point1, point2)
        normalVector = QVector2D(vector.y(), -vector.x())
        limitVector = normalVector * LINE_LIMITER_LENGTH
        angle = math.atan2(vector.y(), vector.x()) / math.pi * 180.0
        center = (point1 + point2) / 2
        pen = QPen(QColor(self.parent.settingsData["LineColor"]),
                   self.parent.settingsData["LineSize"], Qt.SolidLine)
        sceneItems.append(self.scene.addLine(
            point1.x() - limitVector.x(), point1.y() - limitVector.y(),
            point1.x() + limitVector.x(), point1.y() + limitVector.y(),
            pen=pen))
        sceneItems.append(self.scene.addLine(
            point2.x() - limitVector.x(), point2.y() - limitVector.y(),
            point2.x() + limitVector.x(), point2.y() + limitVector.y(),
            pen=pen))
        sceneItems.append(self.scene.addLine(
            point1.x(), point1.y(), point2.x(), point2.y(), pen=pen))
        if label:
            font = QFont("Arial", self.parent.settingsData["FontSize"])
            objectDistance = (imageDistance
                              / self.parent.project.calibrationScale)
            sceneItem = self.scene.addText(
                "{:.1f}".format(objectDistance), font)
            sceneItem.setDefaultTextColor(
                QColor(self.parent.settingsData["FontColor"]))
            sceneItem.setPos(center)
            sceneItem.setRotation(angle)
            sceneItems.append(sceneItem)
        if ortho:
            penOrtho = QPen(QColor(self.parent.settingsData["LineColor"]), 1,
                            Qt.DashLine)
            orthoVector = normalVector * imageDistance / 2.0
            sceneItems.append(self.scene.addLine(
                center.x() - orthoVector.x(), center.y() - orthoVector.y(),
                center.x() + orthoVector.x(), center.y() + orthoVector.y(),
                pen=penOrtho))
        return objectDistance, sceneItems

    def addScaleBar(self):
        """Draw a scale bar with ticks in the center of the image."""
        pixelScale = self.parent.project.calibrationScale
        pixmapSize = self.pixmapItem.pixmap().size()
        point = QPointF()
        point.setX(pixmapSize.width() / 2)
        point.setY(pixmapSize.height() / 2)

        scaleWidth = pixmapSize.width() / pixelScale / 60
        if scaleWidth == 0:
            return
        powTickUnit = math.log10(scaleWidth)
        tickUnit = 10**math.floor(powTickUnit)
        tickRange = int(scaleWidth / tickUnit) * 10
        tickHeight = pixmapSize.height() / 100

        pen = QPen(QColor(self.parent.settingsData["LineColor"]),
                   self.parent.settingsData["LineSize"], Qt.SolidLine)
        font = QFont("Arial", self.parent.settingsData["FontSize"])
        scaleLength = tickRange * pixelScale * tickUnit
        sceneItem = self.scene.addLine(point.x() - scaleLength, point.y(),
                                       point.x() + scaleLength, point.y(),
                                       pen=pen)
        self.scaleBarItems.append(sceneItem)

        if (powTickUnit - math.floor(powTickUnit)) < 0.5:
            ticksX = range(-tickRange, tickRange + 1)
            for tick in ticksX:
                offset = tick * pixelScale * tickUnit
                sceneItem = self.scene.addLine(
                    point.x() + offset, point.y() - 1*tickHeight,
                    point.x() + offset, point.y() + 0, pen=pen)
                self.scaleBarItems.append(sceneItem)
        ticksX = range(-tickRange, tickRange + 1, 5)
        for tick in ticksX:
            offset = tick * pixelScale * tickUnit
            sceneItem = self.scene.addLine(
                point.x() + offset, point.y() - 2*tickHeight,
                point.x() + offset, point.y() + 0, pen=pen)
            self.scaleBarItems.append(sceneItem)
        ticksX = range(-tickRange, tickRange + 1, 10)
        for tick in ticksX:
            offset = tick * pixelScale * tickUnit
            sceneItem = self.scene.addLine(
                point.x() + offset, point.y() - 3*tickHeight,
                point.x() + offset, point.y() + 0, pen=pen)
            self.scaleBarItems.append(sceneItem)
        ticksX = range(-tickRange, tickRange + 1, tickRange)
        for tick in ticksX:
            offset = tick * pixelScale * tickUnit
            sceneItem = self.scene.addLine(
                point.x() + offset, point.y(),
                point.x() + offset, point.y() + 3*tickHeight, pen=pen)
            self.scaleBarItems.append(sceneItem)
            sceneItem = self.scene.addText(
                "{:.0f}".format(tick * tickUnit), font)
            sceneItem.setDefaultTextColor(
                QColor(self.parent.settingsData["FontColor"]))
            sceneItem.setPos(point.x() + offset, point.y() + 2*tickHeight)
            self.scaleBarItems.append(sceneItem)

    def hideScaleBar(self, mode):
        for sceneItem in self.scaleBarItems:
            sceneItem.setVisible(not mode)

    def hideMeasurements(self, mode):
        if self.parent.project.hasSporeMeasurements():
            for measurement in self.parent.project.sporeMeasurements:
                for sceneItem in measurement.sceneItems:
                    sceneItem.setVisible(not mode)
        if self.parent.project.hasLengthMeasurements():
            for measurement in self.parent.project.lengthMeasurements:
                for sceneItem in measurement.sceneItems:
                    sceneItem.setVisible(not mode)

    def applyNewSettings(self):
        """Apply the current line and font settings to all scene items."""
        for sceneItem in self.scene.items():
            if sceneItem.type() == QGraphicsLineItem().type():
                pen = QPen(QColor(self.parent.settingsData["LineColor"]),
                           self.parent.settingsData["LineSize"], Qt.SolidLine)
                sceneItem.setPen(pen)
            elif sceneItem.type() == QGraphicsTextItem().type():
                font = QFont("Arial", self.parent.settingsData["FontSize"])
                sceneItem.setFont(font)
                sceneItem.setDefaultTextColor(
                    QColor(self.parent.settingsData["FontColor"]))

    def mousePressEvent(self, event):
        QGraphicsView.mousePressEvent(self, event)
        point = self.mapToScene(event.pos())
        if event.button() == Qt.LeftButton:
            if QApplication.keyboardModifiers() == Qt.ControlModifier:
                self.setDragMode(QGraphicsView.ScrollHandDrag)
            else:
                if self.action == ACTION_LENGTH_MEAS:
                    self.tmpPoints.append(point)
                    self.tmpPointCount += 1
                    if self.tmpPointCount == 2:
                        length, sceneItems = self.drawLine(
                            self.tmpPoints[0], self.tmpPoints[1], True, False)
                        self.tmpSceneItems.extend(sceneItems)
                        self.parent.addLengthMeasurement(
                            length, self.tmpPoints, self.tmpSceneItems)
                        self.clearMeasurement()
                        self.parent.updateActions()
                elif self.action == ACTION_SPORE_MEAS:
                    self.tmpPoints.append(point)
                    self.tmpPointCount += 1
                    if self.tmpPointCount == 2:
                        length, sceneItems = self.drawLine(
                            self.tmpPoints[0], self.tmpPoints[1], True, True)
                        self.tmpValue = length
                        self.tmpSceneItems.extend(sceneItems)
                    if self.tmpPointCount == 4:
                        orthoItem = self.tmpSceneItems[-1]
                        self.scene.removeItem(orthoItem)
                        length = self.tmpValue
                        width, sceneItems = self.drawLine(
                            self.tmpPoints[2], self.tmpPoints[3], True, False)
                        self.tmpSceneItems.extend(sceneItems)
                        self.parent.addSporeMeasurement(
                            length, width, self.tmpPoints, self.tmpSceneItems)
                        self.clearMeasurement()
                        self.parent.updateActions()
                elif self.action == ACTION_CALIBRATION_MEAS:
                    self.tmpPoints.append(point)
                    self.tmpPointCount += 1
                    if self.tmpPointCount == 2:
                        sceneItem = self.drawLine(
                            self.tmpPoints[0], self.tmpPoints[1], False, False)
                        self.tmpSceneItems.append(sceneItem)
                        pointDifference = self.tmpPoints[1] - self.tmpPoints[0]
                        pixelDistance = math.sqrt(pointDifference.x() ** 2
                                                  + pointDifference.y() ** 2)
                        self.parent.updateCalibrationImageDistance(
                            pixelDistance)
                        self.clearMeasurement()
                        self.parent.updateActions()
            QGraphicsView.mousePressEvent(self, event)

    def mouseReleaseEvent(self, event):
        QGraphicsView.mouseReleaseEvent(self, event)
        if event.button() == Qt.LeftButton:
            self.setDragMode(QGraphicsView.NoDrag)

    def wheelEvent(self, event):
        if event.angleDelta().y() > 0:
            self.zoomIn()
        else:
            self.zoomOut()
        QGraphicsView.wheelEvent(self, event)

    def zoomIn(self):
        self.scale(1.2, 1.2)

    def zoomOut(self):
        self.scale(0.8, 0.8)

    def zoomFit(self):
        self.fitInView(self.sceneRect(), Qt.KeepAspectRatio)
