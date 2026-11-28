<p align="center">
  <img src="icons/MycoSurvey.png" alt="MycoSurvey logo" width="96">
</p>

<h1 align="center">MycoSurvey</h1>

<p align="center">
  A desktop application for measuring microscopic features of fungi
</p>

<p align="center">
  <img alt="Version" src="https://img.shields.io/badge/version-1.2-00b2ff">
  <img alt="Python" src="https://img.shields.io/badge/python-3.11%2B-3776ab">
  <img alt="Qt" src="https://img.shields.io/badge/GUI-PyQt5-41cd52">
  <img alt="License" src="https://img.shields.io/badge/license-GPL--3.0--or--later-blue">
  <a href="https://github.com/bernhard-metzler/myco-survey/releases/latest"><img alt="Download" src="https://img.shields.io/github/v/release/bernhard-metzler/myco-survey?label=download&color=00b2ff"></a>
</p>

---

MycoSurvey helps mycologists measure spores and other microscopic structures
on photos taken through a microscope. You calibrate your camera and objective
once, load the images of a find into a project, click on the outlines of the
spores, and MycoSurvey computes the statistics and the spore formula for you.

<p align="center">
  <img src="ui/Preview.png" alt="MycoSurvey main window with spore measurements, statistics and scale bar">
</p>

## Features

- **Calibration** – derive the scale (pixels per µm) from an image of a stage
  micrometer, and store any number of named calibrations, e.g. one per
  objective (40×, 100×, 400×, 1000×). MycoSurvey checks that the project images
  have the same dimensions as the calibration image.
- **Projects** – combine several images of one find in a project and save it
  as a `.mpj` file, including all measurements.
- **Spore measurement** – measure length and width of a spore with four
  clicks. A dashed guide line perpendicular to the length helps you place the
  width exactly. The length/width ratio *Q* is computed automatically.
- **Length measurement** – measure any other structure (hyphae, basidia,
  cystidia, …) with two clicks.
- **Magnifier** – hold <kbd>Shift</kbd> while measuring to show a magnifying
  lens with a crosshair under the cursor for precise point placement.
- **Statistics** – minimum, 10th percentile, mean, 90th percentile and maximum
  of length, width and *Q* (from three measurements on).
- **Spore formula** – copy the spore formula to the clipboard in one of three
  formats (see below).
- **Spore diagram** – scatter plot of spore length against width, including
  the statistical ranges.
- **Scale bar** – a scale bar that adapts automatically to the calibration,
  can be shown or hidden.
- **Export** – export the annotated image as JPEG and the measurement data
  with statistics as CSV.
- **English and German** – choose the language of the user interface in
  *File → Settings…*; it is applied after restarting MycoSurvey.
- **Customisable** – line colour and width, font colour and size of the
  measurement labels.
- **Supported image formats** – JPEG and BMP.

### Spore formula formats

| Format   | Example |
|----------|---------|
| Simple   | `9.8 x 6.1  Q = 1.6  N = 30` |
| Normal   | `[9.1-10.6] x [5.6-6.7]  Q = [1.5-1.8]  N = 30` |
| Extended | `[(8.7) 9.1-9.8-10.6 (11.2)] x [(5.3) 5.6-6.1-6.7 (7.0)]  Q = [(1.4) 1.5-1.6-1.8 (1.9)]  N = 30` |

*Normal* shows the range between the 10th and 90th percentile, *Extended*
additionally the minimum (in parentheses), the mean and the maximum
(in parentheses). All values are in µm.

## Installation

### Windows

Download the ready-to-use Windows version, no Python installation required:

**[⬇ MycoSurvey_Win_V1.2.zip](https://github.com/bernhard-metzler/myco-survey/releases/download/v1.2/MycoSurvey_Win_V1.2.zip)**
(all versions on the [releases page](https://github.com/bernhard-metzler/myco-survey/releases))

Unzip the file and start `MycoSurvey.exe` in the unzipped folder `MycoSurvey`.

### From source

#### Requirements

- Python 3.11 or newer
- [PyQt5](https://pypi.org/project/PyQt5/)
- [NumPy](https://numpy.org/)
- [Matplotlib](https://matplotlib.org/)

#### Setup

```bash
git clone https://github.com/bernhard-metzler/myco-survey.git
cd myco-survey

python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

pip install PyQt5 numpy matplotlib
```

#### Run

```bash
python MycoSurvey.py
```

> [!NOTE]
> MycoSurvey loads its icons, translations and stylesheet with relative paths
> and stores its settings (`MycoSurvey.cfg`) and calibrations
> (`MycoSurvey.cal`) in the current directory. Always start it from the
> project directory.

## Usage

1. **Calibrate** – *File → Calibration…*: open a photo of a stage micrometer,
   draw a line along a known distance, enter the distance in µm and save the
   calibration under a name.
2. **Create a project** – *File → New Project…*: choose a calibration and
   select the images of your find.
3. **Measure** – use the toolbar on the right:
   - *Spore measurement*: click both ends of the spore length, then both ends
     of the width.
   - *Length measurement*: click the start and the end point.
4. **Evaluate** – the measurement panel shows the measurements and statistics.
   Copy the spore formula or open the spore diagram.
5. **Save and export** – save the project (`.mpj`) and export the image (JPEG)
   or the data (CSV) via *File → Export*.

### Mouse and keyboard

| Action                        | Input |
|-------------------------------|-------|
| Zoom in / out                 | Mouse wheel or toolbar |
| Fit image to window           | Toolbar |
| Pan the image                 | <kbd>Ctrl</kbd> + drag with left mouse button |
| Show magnifier                | Hold <kbd>Shift</kbd> |

A detailed user manual is available in English
([`help/Manual-EN-V1.2.pdf`](help/Manual-EN-V1.2.pdf)) and German
([`help/Anleitung-DE-V1.2.pdf`](help/Anleitung-DE-V1.2.pdf)). *Help → Manual*
opens it in the language of the user interface.

## Building a standalone executable

A [PyInstaller](https://pyinstaller.org/) spec file is included:

```bash
pip install pyinstaller
pyinstaller MycoSurvey.spec
```

The executable is created in `dist/`. Because the resources are not bundled
into it, place it next to the folders `help/`, `icons/`, `lang/` and `style/`.

The Windows release is built by the GitHub Actions workflow
[`windows-release.yml`](.github/workflows/windows-release.yml). Pushing a tag
like `v1.3` builds the zip and attaches it to the release of that tag.

## Translations

The user interface is written in English and ships with a German translation
(`lang/lang_de.ts`). The language is selected in *File → Settings…* and
stored in `MycoSurvey.cfg`; on first start it follows the system language.
To update the translation after changing the source code:

```bash
pylupdate5 MycoSurvey.pro       # update lang/lang_de.ts
# edit lang/lang_de.ts with Qt Linguist
lrelease lang/lang_de.ts       # compile lang/lang_de.qm
```

## Project structure

```
MycoSurvey.py        Main window, data model and entry point
MycoSurvey.pro       Qt project file for the translation tools
MycoSurvey.spec      PyInstaller build configuration
ui/                  Dialogs, panels and the image view
  GraphicsView.py      Image view with measurement tools and magnifier
  MeasurementPanel.py  Measurement tables and statistics
  CalibrationPanel.py  Calibration management
  DiagramDialog.py     Spore diagram (Matplotlib)
  NewProjectDialog.py  Creation of new projects
  SettingsDialog.py    Application settings
  AboutDialog.py       About dialog
icons/               Application and toolbar icons
lang/                Translation files
style/               Qt stylesheet and its icons
help/                User manuals (PDF, English and German)
```

## License

Copyright © 2024 Bernhard Metzler

MycoSurvey is free software: you can redistribute it and/or modify it under
the terms of the [GNU General Public License](https://www.gnu.org/licenses/gpl-3.0.html)
as published by the Free Software Foundation, either version 3 of the License,
or (at your option) any later version.
