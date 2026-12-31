# FileDialog - Qt's own file dialog in the style of the Myco programs
# Copyright (C) 2026 Bernhard Metzler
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

"""Replacements of the static functions of QFileDialog, e.g.
getOpenFileName, showing Qt's own file dialog instead of the dialog of the
desktop: newest files first and Material Symbols as icons. The same file
is used by MycoFolders, MycoSurvey and MycoMap.

The dialog of the desktop, opened by Qt 5 through the XDG desktop portal,
e.g. when started from PyCharm installed as snap, ignores the start
directory and cannot be sorted."""

from pathlib import Path

from PyQt5.QtCore import QDir, QFileInfo, QSize, Qt
from PyQt5.QtGui import QIcon
from PyQt5.QtWidgets import (
    QDialog, QFileDialog, QFileIconProvider, QToolButton, QTreeView
)

# Material Symbols of fonts.google.com/icons as SVG files in style/icons of
# the program. A file <name>_disabled.svg is the icon of the disabled state.
ICONS_PATH = Path(__file__).resolve().parent.parent / 'style' / 'icons'
if not ICONS_PATH.is_dir():
    # E.g. in a bundled program the style folder is in the working directory
    ICONS_PATH = Path('style') / 'icons'
# Column "Date Modified" in the list of Qt's file dialog
DATE_COLUMN = 3
# Icons of the buttons of Qt's file dialog by the object names of the
# buttons
BUTTON_ICONS = {
    'backButton': 'arrow_back',
    'forwardButton': 'arrow_forward',
    'toParentButton': 'arrow_upward',
    'newFolderButton': 'create_new_folder',
    'listModeButton': 'grid_view',
    'detailModeButton': 'view_list',
}
# Icons of the folders and files in Qt's file dialog: of special folders,
# of files by their suffix and of all other files and folders
FOLDER_ICON = 'folder'
HOME_FOLDER_ICON = 'home'
FILE_ICON = 'draft'
FILE_SUFFIX_ICONS = {
    'csv': 'csv',
    'zip': 'folder_zip',
    'json': 'data_object',
    'jpg': 'image',
    'jpeg': 'image',
    'png': 'image',
    'bmp': 'image',
}
ICON_TYPE_ICONS = {
    QFileIconProvider.Computer: 'computer',
    QFileIconProvider.Desktop: 'desktop_windows',
    QFileIconProvider.Trashcan: 'delete',
    QFileIconProvider.Network: 'lan',
    QFileIconProvider.Drive: 'hard_drive',
    QFileIconProvider.Folder: FOLDER_ICON,
    QFileIconProvider.File: FILE_ICON,
}


def loadIcon(name):
    """Returns the icon style/icons/<name>.svg, with the icon
    <name>_disabled.svg for the disabled state if it exists."""
    icon = QIcon(str(ICONS_PATH / (name + '.svg')))
    disabledPath = ICONS_PATH / (name + '_disabled.svg')
    if disabledPath.is_file():
        icon.addFile(str(disabledPath), QSize(), QIcon.Disabled)
    return icon


class MaterialIconProvider(QFileIconProvider):
    """Provides the Material Symbols as icons of the folders and files in
    Qt's file dialog. Without an icon file Qt's icon is used."""
    def __init__(self):
        super().__init__()
        self.icons = {}

    def icon(self, typeOrInfo):
        if isinstance(typeOrInfo, QFileInfo):
            name = self.iconName(typeOrInfo)
        else:
            name = ICON_TYPE_ICONS.get(typeOrInfo)
        if name and name not in self.icons:
            path = ICONS_PATH / (name + '.svg')
            self.icons[name] = loadIcon(name) if path.is_file() else None
        icon = self.icons.get(name)
        return icon if icon is not None else super().icon(typeOrInfo)

    @staticmethod
    def iconName(fileInfo):
        if fileInfo.isDir():
            if QDir(fileInfo.absoluteFilePath()) == QDir.home():
                return HOME_FOLDER_ICON
            return FOLDER_ICON
        return FILE_SUFFIX_ICONS.get(fileInfo.suffix().lower(), FILE_ICON)


def execDialog(parent, caption, directory, nameFilter, fileMode,
               acceptMode=QFileDialog.AcceptOpen, showFolders=True):
    """Shows Qt's own file dialog with the newest files first and returns
    the selected files, an empty list if the dialog was canceled, and the
    selected name filter. Without
    showFolders only the files of the start directory are listed."""
    dialog = QFileDialog(parent, caption, directory, nameFilter)
    dialog.setOption(QFileDialog.DontUseNativeDialog)
    # The size grip in the bottom right corner covers the corner of the
    # Cancel button, the window can still be resized at its border
    dialog.setSizeGripEnabled(False)
    # The dialog does not own the icon provider, it is kept until the
    # dialog is closed
    iconProvider = MaterialIconProvider()
    dialog.setIconProvider(iconProvider)
    dialog.setAcceptMode(acceptMode)
    dialog.setFileMode(fileMode)
    if fileMode == QFileDialog.Directory:
        dialog.setOption(QFileDialog.ShowDirsOnly)
    dialog.setViewMode(QFileDialog.Detail)
    if not showFolders:
        dialog.setFilter(QDir.Files | QDir.NoDotAndDotDot)
    for buttonName, iconName in BUTTON_ICONS.items():
        button = dialog.findChild(QToolButton, buttonName)
        if button is not None and (ICONS_PATH / (iconName + '.svg')).is_file():
            button.setIcon(loadIcon(iconName))
    view = dialog.findChild(QTreeView, 'treeView')
    if view is not None:
        view.sortByColumn(DATE_COLUMN, Qt.DescendingOrder)
    if dialog.exec_() != QDialog.Accepted:
        return [], ""
    return dialog.selectedFiles(), dialog.selectedNameFilter()


def getOpenFileName(parent=None, caption="", directory="", nameFilter="",
                    showFolders=True):
    """Like QFileDialog.getOpenFileName, returns the selected existing file
    and the selected name filter, an empty text if the dialog was canceled."""
    files, selectedFilter = execDialog(
        parent, caption, directory, nameFilter, QFileDialog.ExistingFile,
        showFolders=showFolders)
    return (files[0] if files else ""), selectedFilter


def getOpenFileNames(parent=None, caption="", directory="", nameFilter="",
                     showFolders=True):
    """Like QFileDialog.getOpenFileNames, returns the list of the selected
    existing files and the selected name filter."""
    return execDialog(parent, caption, directory, nameFilter,
                      QFileDialog.ExistingFiles, showFolders=showFolders)


def getSaveFileName(parent=None, caption="", directory="", nameFilter=""):
    """Like QFileDialog.getSaveFileName, returns the file to save and the
    selected name filter, an empty text if the dialog was canceled. Qt
    asks before an existing file is overwritten."""
    files, selectedFilter = execDialog(
        parent, caption, directory, nameFilter, QFileDialog.AnyFile,
        QFileDialog.AcceptSave)
    return (files[0] if files else ""), selectedFilter


def getExistingDirectory(parent=None, caption="", directory=""):
    """Like QFileDialog.getExistingDirectory, returns the selected
    directory, an empty text if the dialog was canceled."""
    files, _ = execDialog(parent, caption, directory, "",
                          QFileDialog.Directory)
    return files[0] if files else ""
