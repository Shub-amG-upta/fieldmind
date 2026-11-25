#!/bin/bash
# Rebuild both paper files and refresh the Desktop copy. Run after ANY change to the paper text (S, 25 Nov: "whenever you add change it in all files").
# Both files have the systems structure (find / explain / fix / detect) since 25 Nov: edit paper.tex AND paper_full_draft.tex (= paper.tex + the long appendix); then run this.
set -e
cd "$(dirname "$0")"
tectonic paper.tex && tectonic paper_full_draft.tex
cp paper_full_draft.pdf /Users/shubhamgupta/Desktop/field-mind/full_draft_paper.pdf
echo "paper.pdf $(pdfinfo paper.pdf | grep Pages), full_draft_paper.pdf $(pdfinfo paper_full_draft.pdf | grep Pages)"
