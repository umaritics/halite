# Halite FYP-I Final Report — Official FAST-NUCES LaTeX Source (Project ID: F26-131)

Canonical LaTeX source for `docs/fyp1-final/FYP1-FinalReport-F26-131-Halite.pdf`, adapted directly from the official FAST-NUCES `fast-nuces-bs.cls` Mid/Final Report template and configured to the exact **FAST-NUCES BS FYP Handbook (3rd Ed., Aug 2026, pp. 17–23)** rules:

- **Paper:** Standard A4 (`8.27" × 11.69"`)
- **Margins:** Top `1.5"`, Bottom `1.0"`, Left `2.0"`, Right `1.0"`
- **Typography:** Times New Roman `11 pt` (`1.5x` line spacing, `6 pt` paragraph spacing), Title `26 pt` bold, Subtitle `20 pt` bold, H1 `16 pt` bold Arial, H2 `14 pt` bold Arial, H3 `13 pt` bold italic Arial, Consolas monospace code
- **Headers & Pagination:** Unnumbered cover page with FAST seal (`ThesisFigs/FASTLogo.jpg`), lowercase Roman numerals (`i, ii, ...`) on frontmatter, Arabic top-right numerals on body chapters (suppressed on chapter first pages while still counted), odd-page Report Title / even-page Chapter Title headers
- **Assets:** Shared directly via `\graphicspath{{./ThesisFigs/}{../report/assets/}}` (all 16 figures + all 4 cleaned navy signatures)

## Building Locally

### Option 1 — Tectonic (recommended; single binary, native Times New Roman & Arial TTF)
```powershell
tectonic -X compile docs/fyp1-final/latex/main.tex
Copy-Item docs/fyp1-final/latex/main.pdf docs/fyp1-final/FYP1-FinalReport-F26-131-Halite.pdf -Force
```

### Option 2 — XeLaTeX + BibTeX (TeX Live / MiKTeX)
```bash
cd docs/fyp1-final/latex
xelatex main.tex
bibtex main
xelatex main.tex
xelatex main.tex
cp main.pdf ../FYP1-FinalReport-F26-131-Halite.pdf
```

### Option 3 — Overleaf (`XeLaTeX` or `pdfLaTeX`)
Upload `docs/fyp1-final/latex/` together with the PNG files from `docs/fyp1-final/report/assets/` into an `assets/` folder (updating `\graphicspath` if flattened), and compile `main.tex` with either **XeLaTeX** (exact system fonts) or **pdfLaTeX** (automatic `mathptmx`/`helvet` fallback).
