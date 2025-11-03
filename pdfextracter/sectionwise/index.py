import pdfplumber
import os
import re
import csv
from PIL import Image
import io

# === CONFIG ===
PDF_PATH = r"C:\aiml\h202.pdf"
OUTPUT_DIR = r"C:\aiml\pdfextracter\sectionwise\output_sections"
os.makedirs(OUTPUT_DIR, exist_ok=True)

# Regex for section detection
SECTION_PATTERN = re.compile(r"(?i)^section\s+(\d{1,3})\s*:")

# --- Helper functions ---
def save_text(section_dir, lines):
    text_path = os.path.join(section_dir, "text.txt")
    with open(text_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print(f"  ✅ Text saved for {os.path.basename(section_dir)}")

def save_table(section_dir, table, table_idx):
    table_dir = os.path.join(section_dir, "tables")
    os.makedirs(table_dir, exist_ok=True)
    table_path = os.path.join(table_dir, f"table_{table_idx}.csv")
    with open(table_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerows(table)
    print(f"  ✅ Table {table_idx} saved for {os.path.basename(section_dir)}")

def save_image(section_dir, image_data, ext, img_idx):
    img_dir = os.path.join(section_dir, "images")
    os.makedirs(img_dir, exist_ok=True)
    img_path = os.path.join(img_dir, f"image_{img_idx}.{ext}")
    image = Image.open(io.BytesIO(image_data))
    image.save(img_path)
    print(f"  ✅ Image {img_idx} saved for {os.path.basename(section_dir)}")

# --- Main logic ---
with pdfplumber.open(PDF_PATH) as pdf:
    current_section = None
    section_lines = []
    section_count = 0
    table_idx = 1
    img_idx = 1

    for page_num, page in enumerate(pdf.pages, start=1):
        print(f"\n📄 Processing Page {page_num}...")

        # Extract lines of text
        text = page.extract_text()
        lines = text.splitlines() if text else []

        for line in lines:
            match = SECTION_PATTERN.match(line.strip())
            if match:
                # Save previous section before starting new one
                if current_section and section_lines:
                    save_text(current_section, section_lines)
                    section_lines = []

                # Create new section folder
                section_num = match.group(1)
                section_count += 1
                current_section = os.path.join(OUTPUT_DIR, f"Section_{section_num}")
                os.makedirs(current_section, exist_ok=True)
                print(f"\n🆕 New section detected: Section {section_num}")

            # Append line to current section
            if current_section:
                section_lines.append(line.strip())

        # Extract tables and save under current section (if any)
        tables = page.extract_tables()
        if current_section and tables:
            for t in tables:
                save_table(current_section, t, table_idx)
                table_idx += 1

        # Extract images and save under current section (if any)
        if current_section and page.images:
            for img in page.images:
                try:
                    image_info = page.extract_image(img["object_id"])
                    image_data = image_info["image"]
                    image_ext = image_info["ext"]
                    save_image(current_section, image_data, image_ext, img_idx)
                    img_idx += 1
                except Exception as e:
                    print(f"  ❌ Failed to extract image: {e}")

    # Save the last section after loop
    if current_section and section_lines:
        save_text(current_section, section_lines)

print("\n🎉 Extraction completed successfully!")
print(f"Sections saved under: {OUTPUT_DIR}")