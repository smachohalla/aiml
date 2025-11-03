import os
import re

# Input text file
input_file = "output.txt"

# Output folder
output_folder = "sections_output"
os.makedirs(output_folder, exist_ok=True)

# Regex pattern:
# ^              → start of line
# section\s+     → the word 'section' (case-insensitive) followed by one or more spaces
# \d{1,3}        → 1 to 3 digits
# :              → a literal colon
pattern = re.compile(r"^(section\s+\d{1,3}:)", re.IGNORECASE)

with open(input_file, "r", encoding="utf-8") as f:
    lines = f.readlines()

current_section_name = None
current_lines = []

for line in lines:
    match = pattern.match(line.strip())
    if match:
        # If we already have a previous section, save it to file
        if current_section_name:
            file_name = re.sub(r'[^\w\- ]', '_', current_section_name)[:50]
            output_path = os.path.join(output_folder, f"{file_name}.txt")
            with open(output_path, "w", encoding="utf-8") as out_file:
                out_file.writelines(current_lines)

        # Start a new section
        current_section_name = match.group(1).replace(" ", "_").replace(":", "")
        current_lines = [line]
    else:
        # Continue collecting lines under current section
        current_lines.append(line)

# Save the last section
if current_section_name:
    file_name = re.sub(r'[^\w\- ]', '_', current_section_name)[:50]
    output_path = os.path.join(output_folder, f"{file_name}.txt")
    with open(output_path, "w", encoding="utf-8") as out_file:
        out_file.writelines(current_lines)

print(f"✅ All sections (matching 'Section [number]:') written to '{output_folder}' folder.")
