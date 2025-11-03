import pdfplumber
import re
import regex
import json
from statistics import mean


if __name__ == "__main__":
    file_path = r"C:\\aiml\\hydrogen-peroxide.pdf"  # change this path
    pattern = re.compile(r"^section\s*[:\s]\s*\d+\s*:?", re.IGNORECASE)
    sectionlines = []
    with pdfplumber.open(file_path) as pdf:
        all_lines = []
        for page in pdf.pages:
            for obj in page.extract_text_lines():
                print(obj["text"])
                if pattern.match(obj["text"]):
                    sectionlines.append(obj)
                all_lines.append(obj["text"])

        if not all_lines:
            print("No text found in the PDF.")
        else:
            print(all_lines)
            
    # Helper: check whether object is within range
    def in_vertical_range(obj, top_y, bottom_y=None):
        if bottom_y is None:
            return obj["top"] >= top_y
        return obj["top"] >= top_y and obj["bottom"] <= bottom_y  
    
    def is_within_rectangle(line, rect, tol=1.0):
        """Return True if line lies inside rectangle (with optional tolerance)."""
        return (
            line["x0"] >= rect["x0"] - tol and
            line["x1"] <= rect["x1"] + tol and
            line["top"] >= rect["top"] - tol and
            line["bottom"] <= rect["bottom"] + tol
        )

    
    def find_containing_rectangle(page, line, tol=1.0):
        for rect in page.rects:
            if is_within_rectangle(line, rect, tol):
                return rect
        for rectline in page.lines:
            if rectline["x0"] <= line["x0"] and rectline["x1"] >= line["x1"]:
                if abs(rectline["top"] - line["top"]) <= tol or abs(rectline["bottom"] - line["bottom"]) <= tol:
                    return rectline    
        return None
          
                
    for i, sectionline in enumerate(sectionlines):
        containingrectangletop = find_containing_rectangle(page, sectionline)
        if(containingrectangletop):
            top_y = containingrectangletop["bottom"]
        else:
            top_y = sectionline["top"] 
        containingrectanglebottom = None
        nextsectionline = sectionlines[i+1]
        for j, page in enumerate(pdf.pages):
            containingrectanglebottom = find_containing_rectangle(page, nextsectionline)
            if(containingrectanglebottom):
                break            
        if(containingrectanglebottom):
            bottom_y = containingrectanglebottom["top"]
        else:
            bottom_y = sectionlines[i+1]["top"] if i+1 < len(sectionlines) else None
        with pdfplumber.open(file_path) as pdf:
            for page in pdf.pages: 

                # --- Get text characters between these lines ---
                chars_between = [c for c in page.chars if in_vertical_range(c, top_y, bottom_y)]

                # --- Get line objects (horizontal/vertical shapes) ---
                lines_between = [l for l in page.lines if in_vertical_range(l, top_y, bottom_y)]

                # --- Get rectangles (like table cells, highlights) ---
                rects_between = [r for r in page.rects if in_vertical_range(r, top_y, bottom_y)]

                # --- Get images ---
                images_between = [i for i in page.images if in_vertical_range(i, top_y, bottom_y)]

                # --- Get text lines (parsed text blocks) ---
                text_lines_between = [
                    t for t in page.extract_text_lines()
                    if in_vertical_range(t, top_y, bottom_y)
                ]

                print("Characters:", len(chars_between))
                print("Lines:", len(lines_between))
                print("Rects:", len(rects_between))
                print("Images:", len(images_between))
                print("Text lines:", len(text_lines_between))
    
            
            
    with open("output1.txt", "w", encoding="utf-8", errors="ignore") as f:
        f.write("\n".join(all_lines))            