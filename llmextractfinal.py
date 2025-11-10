# This script demonstrates the process of taking a PDF, running it through 
# a conceptual 'pymupdf4llm' step to get structured Markdown, and then 
# parsing that Markdown into separate files based on section headers and content type.

import re
import os
import io
import pandas as pd
from typing import Dict, Any, Tuple

# NOTE: You will need to install pandas: pip install pandas

# --- 1. CORE TABLE PARSING LOGIC (Adapted from markdown_table_parser.py) ---

def parse_markdown_table_to_dataframe(markdown_string: str) -> pd.DataFrame | None:
    """
    Parses a pipe-separated Markdown table string into a Pandas DataFrame.
    Returns None if parsing fails.
    """
    try:
        lines = markdown_string.strip().split('\n')
        
        # Identify the separator line (e.g., |:-----|:---:|) and remove it, 
        # as it can interfere with standard CSV reading.
        # This line typically contains '|---|---'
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

# --- 2. MOCK DATA/EXTRACTION (Simulates 'pymupdf4llm' output) ---

def mock_pymupdf4llm_extraction(pdf_path: str) -> str:
    """
    Mocks the output of a hypothetical 'pymupdf4llm.to_markdown(pdf_path)'.
    
    In a real application, you would replace this with the actual library call.
    For example:
    
    import pymupdf4llm
    return pymupdf4llm.to_markdown(pdf_path)
    """
    print(f"INFO: Simulating extraction from '{pdf_path}'...")
    
    # This is a realistic structured markdown output from a PDF.
    return """
# Executive Summary
The company experienced significant growth in Q3, driven primarily by the successful 
launch of the new product line. Market penetration exceeded initial forecasts by 15%.

## Key Performance Indicators
A brief overview of the quarterly results:
| Metric | Q3 Target | Q3 Actual | Variance |
|:-------|:----------|:----------|:---------|
| Revenue | $50M | $55M | +10% |
| Margins | 30% | 32% | +2% |
| User Base | 1.2M | 1.4M | +0.2M |

# Detailed Financials
This section provides in-depth analysis. The revenue streams are diversified. 
[Image: revenue_chart_q3.png] - This image shows the quarterly revenue growth.

# Appendices
Additional technical notes can be found here. There is no structured data in this section.
    """.strip()

# --- 3. SECTION PARSING AND SAVING LOGIC ---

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

    # Use regex to split the string by level 1 or level 2 headers (starts with # or ##)
    # (?m)^(#+ .*) splits on lines starting with one or more '#' followed by a space
    sections = re.split(r'(?m)^(#+ .*)', markdown_string)
    
    # The split includes the delimiter, so we process elements in pairs: (Header, Content)
    # We skip the first element (index 0), which is usually empty or pre-header text.
    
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
            markdown_table = match.group(0)
            table_df = parse_markdown_table_to_dataframe(markdown_table)
            
            if table_df is not None and not table_df.empty:
                csv_filename = f"{safe_filename}_table_{table_index + 1}.csv"
                csv_path = os.path.join(output_dir, csv_filename)
                
                # Save as CSV
                table_df.to_csv(csv_path, index=False)
                print(f"  -> Saved table {table_index + 1} to {csv_filename}")
                
                # Replace the table block with a placeholder in the content string
                non_table_content = non_table_content.replace(markdown_table, 
                                                            f"[TABLE {table_index + 1} SAVED TO {csv_filename}]")

        # --- B. Check for Image References (Placeholder for actual image files) ---
        
        # Find all [Image: filename.ext] tags, typical output of pymupdf4llm for figures
        image_tags = re.findall(r'\[Image: (.*?)\]', non_table_content)
        
        if image_tags:
            print(f"  -> Found {len(image_tags)} image references.")
            # If the original PDF processing saved these images to a temp folder, 
            # you would copy/move them here based on the filename reference (tag).
            non_table_content = re.sub(r'\[Image: .*?\]', '[IMAGE REFERENCE PROCESSED]', non_table_content)

        # --- C. Save Remaining Text Content ---
        
        # After removing/replacing structured elements, save the remaining text.
        final_text_content = non_table_content.strip()
        
        if final_text_content and not final_text_content.startswith('##'): # Avoid saving just a subheader as a file
            text_filename = f"{safe_filename}_text.txt"
            text_path = os.path.join(output_dir, text_filename)
            
            with open(text_path, 'w', encoding='utf-8') as f:
                f.write(final_text_content)
            
            print(f"  -> Saved text content to {text_filename}")


# --- Execution ---

# 1. Define input/output
INPUT_PDF = "report_q3_2024.pdf"
OUTPUT_FOLDER = "extracted_data"

# 2. Extract Markdown (Replace this line with the actual pymupdf4llm call)
# markdown_output = pymupdf4llm.to_markdown(INPUT_PDF)
markdown_output = mock_pymupdf4llm_extraction(INPUT_PDF)

# 3. Parse and Save
parse_and_save_structured_data(markdown_output, OUTPUT_FOLDER)

print("\n--- Workflow Complete ---")
print(f"Data has been structured and saved into the '{OUTPUT_FOLDER}/' directory.")
print("NOTE: The 'pymupdf4llm' step was mocked, and image saving was simulated.")