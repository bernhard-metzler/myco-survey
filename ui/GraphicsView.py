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

from PyQt5.QtCore import Qt, QRectF, QPointF, QEvent
from PyQt5.QtWidgets import (QApplication, QGraphicsScene, QGraphicsView,
                             QGraphicsPixmapItem, QGraphicsTextItem,
                             QGraphicsLineItem, QWidget)
from PyQt5.QtGui import (QPen, QColor, QCursor, QFont, QVector2D, QPainter,
                         QPainterPath)

ACTION_NONE: int = 0
ACTION_LENGTH_MEAS: int = 1
ACTION_SPORE_MEAS: int = 2
ACTION_CALIBRATION_MEAS: int = 3
LINE_LIMITER_LENGTH: int = 5

MAGNIFIER_FACTOR: float = 2.5       # relative to the current zoom level
MAGNIFIER_DIAMETER: int = 200       # px
MAGNIFIER_CROSS_GAP: int = 4        # px, free space in the cross center
MAGNIFIER_BORDER_WIDTH: int = 4     # px
# Colors of the application style (style/Myco.qss)
MAGNIFIER_BACKGROUND_COLOR = "#29282b"
MAGNIFIER_BORDER_COLOR = "#00b2ff"


class Magnifier(QWidget):
    """Round lens showing the scene around a point enlarged.

    The lens is a child of the view port and is centered on the mouse
    position, so the center of the cross marks the point a click would
    measure.
    """

    def __init__(self, view):
        super().__init__(view.viewport())
        self.view = view
        self.scenePoint = QPointF()
        self.setFixedSize(MAGNIFIER_DIAMETER, MAGNIFIER_DIAMETER)
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.hide()

    def showAt(self, viewPoint):
        """Center the lens on a point given in view port coordinates."""
        self.scenePoint = self.view.mapToScene(viewPoint)
        self.move(viewPoint.x() - MAGNIFIER_DIAMETER // 2,
                  viewPoint.y() - MAGNIFIER_DIAMETER // 2)
        self.show()
        self.raise_()
        self.update()

    def paintEvent(self, event):
        # Scene area that fills the lens at the enlarged zoom level
        zoom = self.view.transform().m11() * MAGNIFIER_FACTOR
        sourceSize = MAGNIFIER_DIAMETER / zoom
        source = QRectF(self.scenePoint.x() - sourceSize / 2,
                        self.scenePoint.y() - sourceSize / 2,
                        sourceSize, sourceSize)
        target = QRectF(self.rect())

        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        lens = QPainterPath()
        lens.addEllipse(target.adjusted(1, 1, -1, -1))
        painter.setClipPath(lens)
        painter.fillRect(target, QColor(MAGNIFIER_BACKGROUND_COLOR))
        # Without smoothing, so that the image pixels stay sharp
        painter.setRenderHint(QPainter.SmoothPixmapTransform, False)
        self.view.scene.render(painter, target, source, Qt.IgnoreAspectRatio)

        # Cross with a gap in the center, so the target pixel stays visible
        painter.setClipping(False)
        pen = QPen(QColor(MAGNIFIER_BORDER_COLOR), 1)
        painter.setPen(pen)
        center = target.center()
        armLength = MAGNIFIER_DIAMETER / 2
        gap = MAGNIFIER_CROSS_GAP
        painter.drawLine(QPointF(center.x() - armLength, center.y()),
                         QPointF(center.x() - gap, center.y()))
        painter.drawLine(QPointF(center.x() + gap, center.y()),
                         QPointF(center.x() + armLength, center.y()))
        painter.drawLine(QPointF(center.x(), center.y() - armLength),
                         QPointF(center.x(), center.y() - gap))
        painter.drawLine(QPointF(center.x(), center.y() + gap),
                         QPointF(center.x(), center.y() + armLength))
        # Border inset by half its width, so it is not cut off at the edges
        pen.setWidth(MAGNIFIER_BORDER_WIDTH)
        painter.setPen(pen)
        painter.setBrush(Qt.NoBrush)
        inset = MAGNIFIER_BORDER_WIDTH / 2
        painter.drawEllipse(target.adjusted(inset, inset, -inset, -inset))
        painter.end()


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

        # Magnifier while the Shift key is held down during a measurement.
        # The key events are watched application wide, because the view
        # does not necessarily have the keyboard focus.
        # Do not connect to scene.changed for updating the lens: with a
        # connected changed signal QGraphicsScene switches to a compatibility
        # mode in which the view does not repaint removed items correctly.
        self.magnifier = Magnifier(self)
        self.viewport().setMouseTracking(True)
        QApplication.instance().installEventFilter(self)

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
        self.cancelMeasurement()
        self.action = ACTION_LENGTH_MEAS
        self.setCursor(QCursor(Qt.CrossCursor))

    def addSporeMeasurement(self):
        """Start an interactive spore measurement (four clicks)."""
        self.cancelMeasurement()
        self.action = ACTION_SPORE_MEAS
        self.setCursor(QCursor(Qt.CrossCursor))

    def calibrationMeasurement(self):
        """Remove old lines and start a calibration measurement."""
        self.cancelMeasurement()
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
        self.hideMagnifier()
        self.setCursor(QCursor(Qt.ArrowCursor))

    def cancelMeasurement(self):
        """Discard a started measurement including its drawn lines."""
        for sceneItem in self.tmpSceneItems:
            if sceneItem.scene() is self.scene:
                self.scene.removeItem(sceneItem)
        self.clearMeasurement()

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
                        # Remove the dashed guide line, it does not belong
                        # to the finished measurement
                        orthoItem = self.tmpSceneItems.pop()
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
        # Show newly drawn lines in the lens as well
        if self.magnifier.isVisible():
            self.magnifier.update()

    def mouseDoubleClickEvent(self, event):
        # Two fast clicks arrive as press and double click. QGraphicsView
        # does not pass the double click on to mousePressEvent(), so the
        # second point of a measurement would be lost.
        self.mousePressEvent(event)

    def mouseReleaseEvent(self, event):
        QGraphicsView.mouseReleaseEvent(self, event)
        if event.button() == Qt.LeftButton:
            self.setDragMode(QGraphicsView.NoDrag)

    def mouseMoveEvent(self, event):
        QGraphicsView.mouseMoveEvent(self, event)
        self.updateMagnifier(bool(event.modifiers() & Qt.ShiftModifier))

    def leaveEvent(self, event):
        self.hideMagnifier()
        QGraphicsView.leaveEvent(self, event)

    def scrollContentsBy(self, dx, dy):
        QGraphicsView.scrollContentsBy(self, dx, dy)
        self.updateMagnifier()

    def eventFilter(self, watched, event):
        """Show or hide the magnifier when Shift is pressed or released."""
        if (event.type() in (QEvent.KeyPress, QEvent.KeyRelease)
                and event.key() == Qt.Key_Shift
                and not event.isAutoRepeat()):
            self.updateMagnifier(event.type() == QEvent.KeyPress)
        return False

    def updateMagnifier(self, shiftPressed=None):
        """Show the magnifier at the mouse position if it is wanted.

        It is shown while a measurement is running, the Shift key is held
        down and the mouse is over the image. The mouse cursor is hidden
        meanwhile, the cross of the lens replaces it. Without shiftPressed
        the current state of the Shift key is used.
        """
        if shiftPressed is None:
            shiftPressed = bool(QApplication.keyboardModifiers()
                                & Qt.ShiftModifier)
        viewPoint = self.viewport().mapFromGlobal(QCursor.pos())
        if (self.action != ACTION_NONE and shiftPressed
                and self.isVisible()
                and self.viewport().rect().contains(viewPoint)):
            self.magnifier.showAt(viewPoint)
            self.viewport().setCursor(QCursor(Qt.BlankCursor))
        else:
            self.hideMagnifier()

    def hideMagnifier(self):
        if self.magnifier.isVisible():
            self.magnifier.hide()
            # The view port takes over the cursor of the view again
            self.viewport().unsetCursor()

    def wheelEvent(self, event):
        if event.angleDelta().y() > 0:
            self.zoomIn()
        else:
            self.zoomOut()
        QGraphicsView.wheelEvent(self, event)
        self.updateMagnifier()

    def zoomIn(self):
        self.scale(1.2, 1.2)

    def zoomOut(self):
        self.scale(0.8, 0.8)

    def zoomFit(self):
        self.fitInView(self.sceneRect(), Qt.KeepAspectRatio)
