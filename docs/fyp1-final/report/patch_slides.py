#!/usr/bin/env python3
"""Redraw chosen slides inside a committed deck, leaving every other slide's hand edits untouched.

    cd docs/fyp1-final/report && python patch_slides.py 4 5 7
    cd docs/fyp1-final/report && python patch_slides.py --deck ../FYP1-FinalPresentation-F26-131-Halite-new-poster.pptx 4 5 7
"""

from __future__ import annotations

import sys
from pathlib import Path

from pptx import Presentation
from pptx.oxml.ns import qn

from build_presentation import (
    OUTPUT_PPTX,
    fill_slide_04_iteration_plan,
    fill_slide_05_architecture,
    fill_slide_07_v2_integrity,
)

FILLERS = {4: fill_slide_04_iteration_plan, 5: fill_slide_05_architecture, 7: fill_slide_07_v2_integrity}


def clear_slide(slide) -> None:
    for shape in list(slide.shapes):
        for el in shape._element.iter():
            for attr in (qn("r:embed"), qn("r:id"), qn("r:link")):
                rid = el.get(attr)
                if rid and rid in slide.part.rels:
                    slide.part.drop_rel(rid)
        shape._element.getparent().remove(shape._element)
    bg = slide._element.cSld.find(qn("p:bg"))
    if bg is not None:
        slide._element.cSld.remove(bg)


def main(numbers: list[int], deck: Path = OUTPUT_PPTX) -> None:
    prs = Presentation(str(deck))
    for n in numbers:
        slide = prs.slides[n - 1]
        clear_slide(slide)
        FILLERS[n](slide)
    prs.save(str(deck))
    print(f"Patched slides {numbers} in {deck}")


if __name__ == "__main__":
    args = sys.argv[1:]
    deck = OUTPUT_PPTX
    if args[:1] == ["--deck"]:
        deck, args = Path(args[1]).resolve(), args[2:]
    main([int(a) for a in args] or sorted(FILLERS), deck)
