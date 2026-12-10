# Fonts

Stored here so listing images and printables render the same on any machine
without internet.

| File | Family | Used for | Licence |
|---|---|---|---|
| LinLibertine_R_G.ttf, LinLibertine_RB_G.ttf, LinLibertine_RI_G.ttf | Linux Libertine G | Budget and Resume images (headlines) | SIL Open Font License 1.1 / GPL with font exception (OFL-LinuxLibertine.txt) |
| Rubik-Regular.ttf, Rubik-Bold.ttf | Rubik | Budget and Resume images (labels, body) | SIL Open Font License 1.1 (OFL-Rubik.txt) |
| CormorantGaramond-Light/Medium/SemiBold/MediumItalic.ttf | Cormorant Garamond | Printable calendar: file and images (display) | SIL Open Font License 1.1 (OFL-CormorantGaramond.txt) |
| Jost-Regular/Medium/SemiBold.ttf | Jost | Printable calendar: file and images (labels, numbers) | SIL Open Font License 1.1 (OFL-Jost.txt) |
| ListingSerif-Regular/SemiBold/Italic/MediumItalic.ttf | Listing Serif (derived from Playfair Display) | Printable calendar (seasonal edition): file and images (display) | SIL Open Font License 1.1 (OFL-PlayfairDisplay.txt) |
| IBMPlexSans-Variable.ttf | IBM Plex Sans | Gantt chart images (headlines, labels) | SIL Open Font License 1.1 (OFL-IBMPlexSans.txt) |
| IBMPlexMono-Regular/Medium/SemiBold.ttf | IBM Plex Mono | Gantt chart images (numbers, dates) | SIL Open Font License 1.1 (OFL-IBMPlexMono.txt) |
| PlaywriteUSTrad-Regular/ExtraLight.ttf | Playwrite US Trad (school cursive by TypeTogether) | Cursive worksheets: practice letters, titles and images (Regular); pencil "handwriting" in the completed example (ExtraLight) | SIL Open Font License 1.1 (OFL-PlaywriteUSTrad.txt) |
| Figtree-Regular/SemiBold/ExtraBold.ttf | Figtree | Cursive worksheets: file and images (labels, headlines) | SIL Open Font License 1.1 (OFL-Figtree.txt) |
| PinyonScript-Regular.ttf | Pinyon Script | Thank You Suite: Style 1 script words (PDFs, Slides, Word, images) | SIL Open Font License 1.1 (OFL-PinyonScript.txt) |

Libertine and Rubik were copied unmodified from LibreOffice's bundled fonts. Cormorant Garamond
and Jost come from the Google Fonts repository (github.com/google/fonts, `ofl/`); the static
weights were cut from the variable fonts with fontTools (`varLib.instancer`), because Chromium
prints variable fonts as unnamed Type 3 fonts. Neither font declares a Reserved Font Name, so the OFL
allows these derived files to keep the family names.

Playwrite US Trad and Figtree also come from the Google Fonts repository; their static weights were
cut from the variable fonts the same way. Neither declares a Reserved Font Name.

The licences allow use in commercial images and embedding (subsets) in PDFs sold to buyers. The
font files themselves are never sold or given to buyers.

Playfair Display declares the Reserved Font Name "Playfair Display". Its static weights were cut
with `varLib.instancer` like the fonts above, so as Modified Versions they were renamed to
"Listing Serif" (all name-table entries), as the OFL requires. The licence file stays next to them.

IBM Plex has the Reserved Font Name "Plex", so its files are used exactly as published (no
derived static weights); they are only used in listing images, where the browser handles the
variable font. The Plex Sans file was renamed from `IBMPlexSans[wdth,wght].ttf`; its font data
is unchanged.


Pinyon Script comes unmodified from the Google Fonts repository (`ofl/pinyonscript`, static TrueType). The
Thank You Suite's Word files embed Pinyon Script, Jost and Cormorant Garamond (renamed to their family names
and without the STAT table, which LibreOffice rejects); the OFL allows this because none of them declares a
Reserved Font Name. Playfair Display is never embedded (its derived files may not use that name).
