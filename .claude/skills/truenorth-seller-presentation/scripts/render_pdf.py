#!/usr/bin/env python3
"""
Turn the seller presentation .pptx into a print-ready PDF (US Letter landscape)
and, optionally, page images for a visual check.

    python3 render_pdf.py deck.pptx                 # writes deck.pdf next to it
    python3 render_pdf.py deck.pptx --images qa/    # also writes qa/page-01.jpg ...

The brand fonts (Fraunces, Plus Jakarta Sans) ship in assets/fonts. They are
copied into the user's font folder first, because a PDF rendered without them
falls back to a substitute font and the layout drifts.
Requires LibreOffice (soffice); --images also needs pdftoppm (Poppler).
"""
import argparse
import pathlib
import shutil
import subprocess
import sys
import tempfile

SKILL = pathlib.Path(__file__).resolve().parents[1]
FONTS = SKILL / "assets" / "fonts"


def install_fonts():
    if sys.platform == "darwin":
        dest = pathlib.Path.home() / "Library" / "Fonts"
    elif sys.platform.startswith("win"):
        return False   # install the .ttf files by hand on Windows
    else:
        dest = pathlib.Path.home() / ".fonts"
    dest.mkdir(parents=True, exist_ok=True)
    added = False
    for ttf in FONTS.glob("*.ttf"):
        if not (dest / ttf.name).exists():
            shutil.copy2(ttf, dest / ttf.name)
            added = True
    if added and shutil.which("fc-cache"):
        subprocess.run(["fc-cache", "-f"], check=False, capture_output=True)
    return added


def find_soffice():
    for name in ("soffice", "libreoffice"):
        if shutil.which(name):
            return shutil.which(name)
    mac = pathlib.Path("/Applications/LibreOffice.app/Contents/MacOS/soffice")
    return str(mac) if mac.exists() else None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("deck")
    ap.add_argument("--images", help="folder for page-NN.jpg previews")
    ap.add_argument("--dpi", type=int, default=110)
    a = ap.parse_args()
    deck = pathlib.Path(a.deck).resolve()
    if install_fonts():
        print("installed brand fonts")
    soffice = find_soffice()
    if not soffice:
        sys.exit("LibreOffice not found. Open the .pptx in PowerPoint and use File > Export > PDF instead.")
    with tempfile.TemporaryDirectory() as profile:
        # a throwaway profile keeps a stale or locked user profile from hanging the conversion
        cmd = [soffice, f"-env:UserInstallation=file://{profile}", "--headless", "--convert-to", "pdf", "--outdir", str(deck.parent), str(deck)]
        try:
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=240)
        except subprocess.TimeoutExpired:
            sys.exit("LibreOffice timed out converting the deck.")
    pdf = deck.with_suffix(".pdf")
    if not pdf.exists():
        sys.exit(f"conversion failed:\n{r.stdout}\n{r.stderr}")
    print(f"wrote {pdf}")
    if a.images:
        out = pathlib.Path(a.images)
        out.mkdir(parents=True, exist_ok=True)
        for old in out.glob("page-*.jpg"):
            old.unlink()
        subprocess.run(["pdftoppm", "-jpeg", "-r", str(a.dpi), str(pdf), str(out / "page")], check=True)
        print("wrote", ", ".join(sorted(p.name for p in out.glob("page-*.jpg"))))


if __name__ == "__main__":
    main()
