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

"""Dialog showing the spore measurements as length/width scatter plot."""

from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg
from matplotlib.figure import Figure
from matplotlib.patches import Rectangle
from PyQt5.QtWidgets import QDialog, QVBoxLayout, QDialogButtonBox

# Colors of the application style (style/Myco.qss)
WINDOW_COLOR = "#29282b"
SURFACE_COLOR = "#343438"
LEGEND_COLOR = "#3b3b3d"
TEXT_COLOR = "#ffffff"
SECONDARY_TEXT_COLOR = "#909092"
ACCENT_COLOR = "#00b2ff"
DIVIDER_COLOR = (1.0, 1.0, 1.0, 0.12)    # #1fffffff
FONT_FAMILY = ["Noto Sans", "DejaVu Sans", "sans-serif"]
FONT_SIZE = 10                            # pt, about 13 px of the style


class DiagramDialog(QDialog):
    """Scatter plot of spore length against width.

    sporeData is the array returned by Project.getSporeData() with the
    columns length, width and ratio; statistics is the array returned by
    Project.getSporeStatistics() (rows min, 10 %, mean, 90 %, max).
    """

    def __init__(self, sporeData, statistics, parent=None):
        super().__init__(parent)

        self.setWindowTitle(self.tr("Spore Diagram"))
        self.resize(720, 560)

        figure = Figure(facecolor=WINDOW_COLOR, layout="constrained")
        self.canvas = FigureCanvasQTAgg(figure)
        self.plotScatter(figure, sporeData, statistics)

        self.btClose = QDialogButtonBox(QDialogButtonBox.Close)
        # The Qt translations are not loaded, so translate the text here
        self.btClose.button(QDialogButtonBox.Close).setText(self.tr("Close"))
        self.btClose.rejected.connect(self.reject)

        layout = QVBoxLayout(self)
        layout.addWidget(self.canvas)
        layout.addWidget(self.btClose)

    def plotScatter(self, figure, sporeData, statistics):
        """Draw the measurements, the 10-90 % range and the mean."""
        font = {"family": FONT_FAMILY, "size": FONT_SIZE}
        axes = figure.add_subplot()
        axes.set_facecolor(SURFACE_COLOR)
        for spine in axes.spines.values():
            spine.set_color(DIVIDER_COLOR)
        axes.tick_params(colors=SECONDARY_TEXT_COLOR,
                         labelsize=FONT_SIZE, labelfontfamily=FONT_FAMILY)
        axes.grid(True, color=DIVIDER_COLOR, linewidth=0.8)
        axes.set_axisbelow(True)
        axes.set_xlabel(self.tr("Length (um)"), color=TEXT_COLOR,
                        fontdict=font)
        axes.set_ylabel(self.tr("Width (um)"), color=TEXT_COLOR,
                        fontdict=font)

        measurementCount = len(sporeData)
        axes.set_title(self.tr("N = {}").format(measurementCount),
                       color=TEXT_COLOR, fontdict=font, loc="left")
        if measurementCount == 0:
            return

        lengths = sporeData[:, 0]
        widths = sporeData[:, 1]
        axes.scatter(lengths, widths, s=36, color=ACCENT_COLOR, alpha=0.8,
                     edgecolors="none", label=self.tr("Measurements"),
                     zorder=3)

        # The statistics are only valid with at least three measurements
        # (see Project.getSporeStatistics()).
        if measurementCount >= 3:
            rangeFrame = Rectangle(
                (statistics[1, 0], statistics[1, 1]),
                statistics[3, 0] - statistics[1, 0],
                statistics[3, 1] - statistics[1, 1],
                fill=False, edgecolor=SECONDARY_TEXT_COLOR, linestyle="--",
                linewidth=1.2, label=self.tr("10-90 % range"), zorder=2)
            axes.add_patch(rangeFrame)
            axes.scatter(statistics[2, 0], statistics[2, 1], s=160,
                         marker="+", color=TEXT_COLOR, linewidths=2,
                         label=self.tr("Mean"), zorder=4)

        # Small margin so that no point lies on the axes
        axes.margins(0.1)
        legend = axes.legend(loc="best", facecolor=LEGEND_COLOR,
                             edgecolor="none", labelcolor=TEXT_COLOR,
                             prop=font, framealpha=1.0)
        legend.get_frame().set_boxstyle("square")
