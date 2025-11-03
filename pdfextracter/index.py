import pdfplumber
import os
import re
import pandas as pd
from PIL import Image

# ---------- CONFIG ----------
PDF_PATH = "C:\\aiml\\hydrogen-peroxide.pdf"       # Path to your PDF
OUTPUT_DIR = "output"         # Output folder for extracted content
SECTION_PATTERN = re.compile(r"section\s*:\s*(\d+)", re.IGNORECASE)
# ----------------------------

def ensure_dir(path):
    os.makedirs(path, exist_ok=True)

def extract_pdf(pdf_path):
    with pdfplumber.open(pdf_path) as pdf:
        all_sections = {}
        current_section = "Unknown"
        buffer_text = ""

        for page_num, page in enumerate(pdf.pages, start=1):
            text = page.extract_text() or ""

            # Find all section headers in this page
            matches = list(SECTION_PATTERN.finditer(text))

            if matches:
                for i, match in enumerate(matches):
                    # Save previous section’s text if available
                    if buffer_text.strip():
                        all_sections.setdefault(current_section, {"text": "", "tables": [], "images": []})
                        all_sections[current_section]["text"] += buffer_text.strip() + "\n"
                        buffer_text = ""

                    # Start a new section
                    section_num = match.group(1)
                    current_section = f"Section_{section_num}"

                    # Text after this section header (till next header or page end)
                    start_idx = match.end()
                    end_idx = matches[i + 1].start() if i + 1 < len(matches) else len(text)
                    section_text = text[start_idx:end_idx].strip()
                    buffer_text += section_text + "\n"
            else:
                # No section header found on this page
                buffer_text += text + "\n"

            # Extract tables
            tables = page.extract_tables()
            if tables:
                all_sections.setdefault(current_section, {"text": "", "tables": [], "images": []})
                for table in tables:
                    df = pd.DataFrame(table)
                    all_sections[current_section]["tables"].append(df)

            # Extract images
            images = page.images
            if images:
                all_sections.setdefault(current_section, {"text": "", "tables": [], "images": []})
                for i, img in enumerate(images):
                    try:
                        # Crop image from PDF page
                        cropped = page.crop((img["x0"], img["top"], img["x1"], img["bottom"]))
                        image = cropped.to_image(resolution=300)
                        all_sections[current_section]["images"].append(image)
                    except Exception as e:
                        print(f"⚠️ Failed to extract image on page {page_num}: {e}")

        # Save last buffered section text
        if buffer_text.strip():
            all_sections.setdefault(current_section, {"text": "", "tables": [], "images": []})
            all_sections[current_section]["text"] += buffer_text.strip()

    return all_sections


def save_sections(sections, base_dir):
    ensure_dir(base_dir)
    for section_name, content in sections.items():
        section_dir = os.path.join(base_dir, section_name)
        ensure_dir(section_dir)

        # Save text
        if content.get("text"):
            txt_path = os.path.join(section_dir, f"{section_name}.txt")
            with open(txt_path, "w", encoding="utf-8") as f:
                f.write(content["text"])

        # Save tables
        if content.get("tables"):
            xls_path = os.path.join(section_dir, f"{section_name}.xlsx")
            with pd.ExcelWriter(xls_path) as writer:
                for idx, df in enumerate(content["tables"], start=1):
                    df.to_excel(writer, sheet_name=f"Table_{idx}", index=False)

        # Save images
        for idx, img in enumerate(content.get("images", []), start=1):
            img_path = os.path.join(section_dir, f"image_{idx}.png")
            try:
                pil_img = img.original  # get PIL Image
                pil_img.save(img_path)
            except Exception:
                img.save(img_path)

    print(f"\n✅ Extraction complete! Results saved under: {base_dir}")


if __name__ == "__main__":
    sections = extract_pdf(PDF_PATH)
    save_sections(sections, OUTPUT_DIR)
