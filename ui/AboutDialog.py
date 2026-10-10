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

"""Dialog with version, copyright and license information."""

from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import QDialog, QLabel, QDialogButtonBox, QVBoxLayout
from PyQt5.QtGui import QFont, QImage, QPixmap


class AboutDialog(QDialog):
    """Modal dialog showing information about MycoSurvey."""

    def __init__(self, parent=None):
        super().__init__(parent)

        self.setWindowTitle(self.tr("About MycoSurvey"))
        self.setMinimumWidth(640)
        image = QImage("icons/About.png")
        lbIcon = QLabel()
        lbIcon.setPixmap(QPixmap.fromImage(image))
        lbIcon.setAlignment(Qt.AlignHCenter)
        strTitle = "MycoSurvey 1.1"
        lbTitle = QLabel(strTitle)
        lbTitle.setFont(QFont("Arial", 16))
        lbTitle.setAlignment(Qt.AlignHCenter)
        lbTitle.setMinimumHeight(30)
        lbTitle.setMinimumWidth(320)
        strDescription = self.tr(
            "A program for measuring microscopic features of fungi.")
        lbDescription = QLabel(strDescription)
        lbDescription.setAlignment(Qt.AlignHCenter)
        lbDescription.setMinimumHeight(40)
        strCopyright = self.tr("MycoSurvey © 2024 Bernhard Metzler")
        lbCopyright = QLabel(strCopyright)
        lbCopyright.setAlignment(Qt.AlignHCenter)
        lbCopyright.setMinimumHeight(40)
        strLicense1 = self.tr(
            "MycoSurvey is released under the GNU General Public License - "
            "Version 3 (GPLv3).")
        strLicense2 = self.tr(
            "You are free to use for any purpose, free to change, "
            "free to distribute.")
        strLicense3 = self.tr(
            "This program comes with absolutely no warranty.")
        lbLicense1 = QLabel(strLicense1)
        lbLicense2 = QLabel(strLicense2)
        lbLicense3 = QLabel(strLicense3)
        lbLicense1.setAlignment(Qt.AlignHCenter)
        lbLicense2.setAlignment(Qt.AlignHCenter)
        lbLicense3.setAlignment(Qt.AlignHCenter)
        lbLicense3.setMinimumHeight(40)
        strAttribution = self.tr("MycoSurvey is based on the Qt Framework.")
        lbAttribution = QLabel(strAttribution)
        lbAttribution.setAlignment(Qt.AlignHCenter)
        lbAttribution.setMinimumHeight(50)
        btOk = QDialogButtonBox()
        btOk.setStandardButtons(QDialogButtonBox.Ok)
        btOk.setCenterButtons(True)
        layout = QVBoxLayout(self)
        layout.addWidget(lbIcon)
        layout.addWidget(lbTitle)
        layout.addWidget(lbDescription)
        layout.addWidget(lbCopyright)
        layout.addWidget(lbLicense1)
        layout.addWidget(lbLicense2)
        layout.addWidget(lbLicense3)
        layout.addWidget(lbAttribution)
        layout.addWidget(btOk)

        btOk.accepted.connect(self.accept)
