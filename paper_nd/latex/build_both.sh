#!/bin/bash
# Rebuild both paper files and refresh the Desktop copy. Run after ANY change to the paper text (S, 25 Nov: "whenever you add change it in all files").
# Edit paper.tex AND paper_full_draft.tex (the full draft = paper.tex + appendix); then run this.
set -e
cd "$(dirname "$0")"
tectonic paper.tex && tectonic paper_full_draft.tex
cp paper_full_draft.pdf /Users/shubhamgupta/Desktop/field-mind/full_draft_paper.pdf
echo "paper.pdf $(pdfinfo paper.pdf | grep Pages), full_draft_paper.pdf $(pdfinfo paper_full_draft.pdf | grep Pages)"
