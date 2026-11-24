#!/bin/bash
# Rebuild both paper files and refresh the Desktop copy. Run after ANY change to the paper text (S, 25 Nov: "whenever you add change it in all files").
# Edit paper.tex, paper_full_draft.tex (= paper.tex + appendix) AND paper_systems.tex (= full draft with the find/explain/fix/detect structure); then run this.
set -e
cd "$(dirname "$0")"
tectonic paper.tex && tectonic paper_full_draft.tex && tectonic paper_systems.tex
cp paper_full_draft.pdf /Users/shubhamgupta/Desktop/field-mind/full_draft_paper.pdf
cp paper_systems.pdf /Users/shubhamgupta/Desktop/field-mind/full_draft_paper_systems.pdf
echo "systems $(pdfinfo paper_systems.pdf | grep Pages); paper.pdf $(pdfinfo paper.pdf | grep Pages), full_draft_paper.pdf $(pdfinfo paper_full_draft.pdf | grep Pages)"
