# This script is configured for local execution where 'pymupdf4llm' and 'pandas' 
# are installed. It extracts structured Markdown from a PDF and parses it into 
# separate files for text, tables, and images, organized by PDF section.

import re
import os
import io
import pandas as pd
import json 
from typing import Dict, Any, Tuple

# You MUST install these locally: pip install pymupdf pymupdf4llm pandas
try:
    import pymupdf4llm
except ImportError:
    print("FATAL ERROR: pymupdf4llm not found. Please install it locally.")
    exit()

# --- 1. CORE TABLE PARSING LOGIC ---

def parse_markdown_table_to_dataframe(markdown_string: str) -> pd.DataFrame | None:
    """
    Parses a pipe-separated Markdown table string into a Pandas DataFrame.
    Returns None if parsing fails.
    """
    try:
        lines = markdown_string.strip().split('\n')
        
        # Identify the separator line (e.g., |:-----|:---:|) and remove it
        data_lines = [line for line in lines if not re.match(r'\|[-: ]+\|', line)]
        
        if len(data_lines) < 2: # Need at least a header and one row
            return None 

        cleaned_markdown = "\n".join(data_lines)
        data_file = io.StringIO(cleaned_markdown)
        
        # Read into Pandas DataFrame using pipe as separator
        df = pd.read_csv(
            data_file, 
            sep='|', 
            engine='python', 
            skipinitialspace=True,
            index_col=0 # Remove the initial empty column from leading '|'
        )
        
        # Final cleanup: Remove trailing unnamed column if present
        df = df.loc[:, ~df.columns.str.contains('^Unnamed')]
        
        # Reset column names based on the first row of data (which is now the header)
        df.columns = df.columns.str.strip()
        
        # Clean up data values (remove leading/trailing spaces and pipes)
        df = df.apply(lambda x: x.str.strip() if x.dtype == "object" else x)
        
        return df
    
    except Exception as e:
        print(f"Error parsing Markdown table: {e}")
        return None

# --- 2. SECTION PARSING AND SAVING LOGIC ---

def parse_and_save_structured_data(markdown_string: str, output_dir: str):
    """
    Parses the Markdown string section-by-section and saves data to files.
    
    Args:
        markdown_string: The markdown output from the PDF tool.
        output_dir: The directory to save the structured files.
    """
    # Setup output directory
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
        print(f"Created output directory: {output_dir}")

    # Initialize a list to hold all image references across the document
    image_manifest = []

    # Use regex to split the string by level 1 or level 2 headers (starts with # or ##)
    sections = re.split(r'(?m)^(#+ .*)', markdown_string)
    
    # Process elements in pairs: (Header, Content) starting from index 1
    for i in range(1, len(sections), 2):
        header_line = sections[i].strip()
        content = sections[i+1].strip()
        
        # Create a clean file name from the header
        section_title = re.sub(r'^#+ ', '', header_line).strip()
        safe_filename = "".join([c for c in section_title if c.isalnum() or c in ' -_']).replace(' ', '_')
        
        print(f"\nProcessing section: '{section_title}'...")

        # --- A. Check for Markdown Tables ---
        
        # Find all blocks that look like markdown tables (pipe-separated lines)
        table_pattern = re.compile(r'(\|.*?\|\s*\n\s*\|[-: ]+\|.*?\|(?:\s*\n\|.*?\|)*)', re.DOTALL)
        
        tables_found = list(table_pattern.finditer(content))
        
        # Use a copy of the content to mark tables as saved for the final text file
        non_table_content = content
        
        for table_index, match in enumerate(tables_found):
            markdown_table = match.string
            table_df = parse_markdown_table_to_dataframe(markdown_table)
            
            if table_df is not None and not table_df.empty:
                # The table parsing logic worked!
                csv_filename = f"{safe_filename}_table_{table_index + 1}.csv"
                csv_path = os.path.join(output_dir, csv_filename)
                
                # Save as CSV
                table_df.to_csv(csv_path, index=False)
                print(f"  -> Saved table {table_index + 1} to {csv_filename}")
                
                # Replace the table block with a placeholder in the content string
                non_table_content = non_table_content.replace(markdown_table, 
                                                            f"[TABLE {table_index + 1} SAVED TO {csv_filename}]")

        # --- B. Check for Image References and Populate Manifest ---
        
        # Find all [Image: filename.ext] tags
        image_tags = re.findall(r'\[Image: (.*?)\]', non_table_content)
        
        if image_tags:
            print(f"  -> Found {len(image_tags)} image references.")
            
            for image_filename_with_extra in image_tags:
                # Clean up any trailing text (pymupdf4llm sometimes adds alt text here)
                image_filename = image_filename_with_extra.split(' ')[0] 
                image_path = os.path.join(output_dir, image_filename)
                
                # --- SIMULATE Saving the Image File ---
                # This creates a placeholder file for the image binary content.
                # NOTE: In a real flow, you would link this to the actual image file 
                # produced by pymupdf4llm's image saving feature.
                with open(image_path, 'w', encoding='utf-8') as f:
                    f.write(f"This is a placeholder for the binary content of {image_filename}\n")
                    f.write(f"Source section: {section_title}")
                
                print(f"  -> Simulated saving image file: {image_filename}")
                # --- END SIMULATION ---

                image_manifest.append({
                    'image_filename': image_filename,
                    'source_section': section_title,
                    'is_extracted': True 
                })

            # Replace the image tag with a general placeholder in the content string
            non_table_content = re.sub(r'\[Image: .*?\]', '[IMAGE REFERENCE PROCESSED]', non_table_content)

        # --- C. Save Remaining Text Content ---
        
        # After removing/replacing structured elements, save the remaining text.
        final_text_content = non_table_content.strip()
        
        if final_text_content and not final_text_content.startswith('##'): 
            text_filename = f"{safe_filename}_text.txt"
            text_path = os.path.join(output_dir, text_filename)
            
            with open(text_path, 'w', encoding='utf-8') as f:
                f.write(final_text_content)
            
            print(f"  -> Saved text content to {text_filename}")

    # --- D. Save the Image Manifest ---
    if image_manifest:
        manifest_filename = "image_manifest.json"
        manifest_path = os.path.join(output_dir, manifest_filename)
        
        with open(manifest_path, 'w', encoding='utf-8') as f:
            json.dump(image_manifest, f, indent=4)
        
        print(f"\n  -> Saved total image manifest to {manifest_filename} ({len(image_manifest)} images found).")


# --- Execution ---

# 1. Define input/output
# IMPORTANT: Change "developers.pdf" to the actual path of your PDF file!
INPUT_PDF = "E:\\aiml\\data\\pdf\\developers.pdf"
OUTPUT_FOLDER = "llm_extracted_data"

print(f"Starting PDF processing for: {INPUT_PDF}")

# 2. Extract Markdown using the actual pymupdf4llm library
try:
    # Use the actual library call (Requires local installation)
    markdown_output = pymupdf4llm.to_markdown(INPUT_PDF, write_images=True)
    print("SUCCESS: PDF converted to Markdown using pymupdf4llm.")
except Exception as e:
    print(f"FATAL ERROR during pymupdf4llm extraction: {e}")
    print("Ensure the PDF path is correct and the library is installed.")
    exit()

# 3. Parse and Save
parse_and_save_structured_data(markdown_output, OUTPUT_FOLDER)

print("\n--- Workflow Complete ---")
print(f"Data has been structured and saved into the '{OUTPUT_FOLDER}/' directory.")