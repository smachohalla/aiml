import fitz  # PyMuPDF
import re
import os
import pandas as pd

# -------- CONFIGURATION --------
pdf_path = r"C:\\aiml\\hydrogen-peroxide.pdf"
output_dir = "extracted_sections"
os.makedirs(output_dir, exist_ok=True)

# Regex pattern for section headers
pattern = re.compile(r"^section\s*[:\s]\s*\d+\s*:?", re.IGNORECASE)

# -------- HELPER FUNCTIONS --------
# def sanitize_filename(name):
#     return re.sub(r'[^a-zA-Z0-9_\-]', '_', name)

def sanitize_filename(name, max_length=50):
    """Return a safe, short filename (Windows-compatible)."""
    # Remove invalid chars
    safe = re.sub(r'[^a-zA-Z0-9_\-]', '_', name)
    # Truncate if too long
    return safe[:max_length]

def save_text(section_name, text):
    folder = os.path.join(output_dir, section_name)
    os.makedirs(folder, exist_ok=True)
    with open(os.path.join(folder, "text.txt"), "w", encoding="utf-8") as f:
        f.write(text)

def save_table(section_name, table_data, idx):
    folder = os.path.join(output_dir, section_name)
    os.makedirs(folder, exist_ok=True)
    df = pd.DataFrame(table_data)
    df.to_csv(os.path.join(folder, f"table_{idx}.csv"), index=False)

def save_image(section_name, pix, idx):
    folder = os.path.join(output_dir, section_name, "images")
    os.makedirs(folder, exist_ok=True)
    image_path = os.path.join(folder, f"img_{idx}.png")
    pix.save(image_path)

# -------- MAIN EXTRACTION LOGIC --------
with fitz.open(pdf_path) as doc:
    section_positions = []
    
    # 1️⃣ Find all section headers and their positions
    for page_index, page in enumerate(doc):
        blocks = page.get_text("blocks")
        for b in blocks:
            text = b[4].strip()
            if pattern.match(text):
                section_positions.append({
                    "page": page_index,
                    "y": b[1],
                    "text": text
                })

    # 2️⃣ Sort section positions by page, then y position
    section_positions.sort(key=lambda x: (x["page"], x["y"]))

    # 3️⃣ Extract content between sections
    for i, section in enumerate(section_positions):
        current_page = section["page"]
        current_y = section["y"]
        section_name = sanitize_filename(section["text"])

        # Define next boundary
        if i + 1 < len(section_positions):
            next_page = section_positions[i + 1]["page"]
            next_y = section_positions[i + 1]["y"]
        else:
            next_page = len(doc) - 1
            next_y = float('inf')

        collected_text = []
        table_counter = 1
        image_counter = 1

        for page_num in range(current_page, next_page + 1):
            page = doc[page_num]

            # Text extraction between Y-ranges
            blocks = page.get_text("blocks")
            for b in blocks:
                y0, y1, text = b[1], b[3], b[4].strip()
                if (page_num == current_page and y0 < current_y):
                    continue
                if (page_num == next_page and y1 > next_y):
                    continue
                collected_text.append(text)
            save_text(section_name, "\n".join(collected_text))    

            # Image extraction
            for img_index, img in enumerate(page.get_images(full=True)):
                xref = img[0]
                pix = fitz.Pixmap(doc, xref)
                if pix.n < 5:  # GRAY or RGB
                    save_image(section_name, pix, image_counter)
                else:  # CMYK
                    pix = fitz.Pixmap(fitz.csRGB, pix)
                    save_image(section_name, pix, image_counter)
                image_counter += 1
                pix = None

            # Table-like text detection (rudimentary)
            tables = [b[4].split() for b in blocks if '\t' in b[4]]
            for t in tables:
                save_table(section_name, [t], table_counter)
                table_counter += 1

print(f"✅ Extraction complete! Results saved in: {output_dir}")
