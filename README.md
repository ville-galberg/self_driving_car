# An Autonomous Driving Stack in CARLA — write-up skeleton

Sensor suite: camera + radar (+ GNSS/IMU). Lidar is prepared but switched off.

## Build

    make            # one-off build
    make watch      # rebuild on save
    make clean      # remove aux files

Requires a TeX Live installation with `latexmk`. The bibliography uses
`natbib` + `bibtex` (not `biber`), so no extra setup is needed.

## Layout

    main.tex                 document root, \input order lives here
    preamble.tex             packages, theorem environments, listings style
    macros.tex               all custom math macros — edit here, never inline
    refs.bib                 seeded bibliography
    chapters/                one file per chapter (04b = lidar, switchable)
    appendix/                appendices
    figures/                 put .pdf / .png figures here (\graphicspath is set)

## Adding lidar

In `main.tex`, change

    \withlidarfalse

to

    \withlidartrue

That pulls in `chapters/04b-lidar-processing.tex`, the lidar sections in the
sensor, ego-state and fusion chapters, and the lidar rows in the ablation table.
Everything else is already written against the common measurement interface
(Section "A common measurement interface" in chapter 2), so on the code side
adding lidar is the four-step checklist in the "Adding a sensor" section of
chapter 6. Keep the code mirroring that: a `Measurement` type and a
`SensorModel` interface (`h`, `jacobian`, `noise`), and a sensor rig defined in
config.

## Drafting macros

`macros.tex` defines three margin-note commands:

    \todo{...}        red    — something still to derive or write
    \note{...}        blue   — a reminder to yourself
    \wentwrong{...}   orange — a failure worth documenting

Each chapter ends with a "What went wrong" section. Fill these in as you go;
they are the parts you will actually reread.

To produce a clean copy, redefine the three macros in `macros.tex` to swallow
their argument:

    \renewcommand{\todo}[1]{}

## Writing order

Write each chapter while building that component, not afterwards. The math is
fresh exactly once.
