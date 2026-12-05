#!/bin/bash
# Rebuild both paper files and refresh the Desktop copy. Run after ANY change to the paper text (S, 25 Nov: "whenever you add change it in all files").
# Both files have the systems structure (find / explain / fix / detect) since 25 Nov: edit paper.tex AND paper_full_draft.tex (= paper.tex + the long appendix); then run this.
set -e
cd "$(dirname "$0")"
tectonic paper.tex && tectonic paper_full_draft.tex
[ -d /Users/shubhamgupta/Desktop/field-mind ] && cp paper_full_draft.pdf /Users/shubhamgupta/Desktop/field-mind/final_draft_paper.pdf  # renamed from full_draft_paper.pdf (S, 2 Dec)
echo "paper.pdf $(pdfinfo paper.pdf | grep Pages), final_draft_paper.pdf $(pdfinfo paper_full_draft.pdf | grep Pages)"
