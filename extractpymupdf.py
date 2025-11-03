import fitz  # PyMuPDF
import re

# --- Regex pattern for section headers ---
pattern = re.compile(r"^section\s*[:\s]\s*\d+\s*:?", re.IGNORECASE)

# --- Path to your PDF file ---
file_path = r"C:\\aiml\\hydrogen-peroxide.pdf"

# --- List to store matching section lines ---
section_lines = []

# --- Open the PDF ---
with fitz.open(file_path) as doc:
    for page_number, page in enumerate(doc, start=1):
        text = page.get_text("text")  # Extract all text from the page
        lines = text.splitlines()     # Split text into individual lines
        
        for line in lines:
            if pattern.match(line.strip()):  # Check regex match
                section_lines.append({
                    "page": page_number,
                    "text": line.strip()
                })

# --- Print all matched section lines ---
print("\nMatched section lines:")
for item in section_lines:
    print(f"Page {item['page']}: {item['text']}")
