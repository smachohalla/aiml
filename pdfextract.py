import pdfplumber
import re
import regex
import json
from statistics import mean

def extract_sections_from_pdf(file_path):
    """
    Extracts sections from a PDF based on font size, boldness, and spacing.
    Larger or bold text lines are treated as section headings.
    """
    sections = []
    current_section = {"title": None, "content": ""}
    
    with pdfplumber.open(file_path) as pdf:
        all_lines = []
        for page in pdf.pages:
            for obj in page.extract_text_lines():
                print(obj["text"])
                all_lines.append(obj["text"])

        if not all_lines:
            return []

        # Group words into lines by 'top' position
        lines_by_y = {}
        for w in all_lines:
            y = round(w["top"])
            lines_by_y.setdefault(y, []).append(w)

        sorted_lines = sorted(lines_by_y.items(), key=lambda x: x[0])

        # Compute average font size
        avg_font_size = mean([w["size"] for w in all_lines])
        heading_threshold = avg_font_size * 1.2  # anything 20% larger than normal

        for _, words in sorted_lines:
            line_text = " ".join([w["text"] for w in words]).strip()
            if not line_text:
                continue

            font_sizes = [w["size"] for w in words]
            font_names = [w["fontname"] for w in words]

            is_bold = any("Bold" in name or "bold" in name for name in font_names)
            is_large = mean(font_sizes) > heading_threshold

            # Treat as a heading if large or bold and not JSON-like
            if (is_bold or is_large) and not re.search(r'[{}":]', line_text):
                # Start new section
                if current_section["content"].strip():
                    sections.append(current_section)
                    current_section = {"title": None, "content": ""}
                current_section["title"] = line_text
            else:
                current_section["content"] += line_text + "\n"

        # Add the last section
        if current_section["content"].strip():
            sections.append(current_section)

    return sections


def extract_json_from_text(text):
    """
    Extract all JSON-like blocks from text.
    """
    json_pattern = regex.compile(r'\{(?:[^{}]|(?R))*\}', re.DOTALL)
    matches = json_pattern.findall(text)
    json_objects = []
    for match in matches:
        try:
            obj = json.loads(match)
            json_objects.append(obj)
        except json.JSONDecodeError:
            continue
    return json_objects


def extract_json_sectionwise_from_pdf(file_path):
    sections = extract_sections_from_pdf(file_path)
    results = []

    for sec in sections:
        jsons = extract_json_from_text(sec["content"])
        results.append({
            "title": sec["title"],
            "text_preview": sec["content"][:200] + "...",
            "json_objects": jsons
        })

    return results


# Example usage
if __name__ == "__main__":
    file_path = r"C:\\aiml\\h202.pdf"  # change this path
    extracted = extract_json_sectionwise_from_pdf(file_path)
    with open("output.txt", "w") as f:
        for sec in extracted:
            print(f"\n=== SECTION: {sec['title'] or 'Untitled'} ===")
            f.write("\n=== SECTION: {sec['title'] or 'Untitled'} ===")
            print(sec["text_preview"])
            # with open("output.txt", "w") as f:
            f.write(sec["text_preview"])
            print(f"Found {len(sec['json_objects'])} JSON objects")
            # with open("output.txt", "w") as f:
            f.write(f"Found {len(sec['json_objects'])} JSON objects")
            for j in sec["json_objects"]:
                print(json.dumps(j, indent=2))
            # with open("output.txt", "w") as f:
                f.write(json.dumps(j, indent=2))            
