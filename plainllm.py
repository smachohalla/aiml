# This is the simplest code to extract structured Markdown from a PDF 
# using the PyMuPDF4LLM library (the "LLM library" you mentioned).

import pymupdf4llm
import os

# --- Configuration ---
# IMPORTANT: Change this path to your actual PDF file location.
# Example: INPUT_PDF = "C:\\Users\\YourName\\Documents\\report.pdf"
INPUT_PDF = "E:\\aiml\\data\\pdf\\h202.pdf"
OUTPUT_MD_FILE = "extracted_output.md"
# If you want to extract images as separate files in the same directory:
EXTRACT_IMAGES = True

# --- Extraction Logic ---

if not os.path.exists(INPUT_PDF):
    print(f"Error: PDF file not found at '{INPUT_PDF}'. Please check the path.")
else:
    try:
        print(f"Starting extraction for: {INPUT_PDF}")
        
        # This is the core line: it converts the PDF content into a structured Markdown string.
        markdown_output = pymupdf4llm.to_markdown(
            INPUT_PDF, 
            write_images=EXTRACT_IMAGES
        )
        
        # Save the result to a Markdown file
        with open(OUTPUT_MD_FILE, "w", encoding="utf-8") as f:
            f.write(markdown_output)
            
        print(f"SUCCESS: Markdown content saved to {OUTPUT_MD_FILE}")
        
        if EXTRACT_IMAGES:
            print("Note: If the PDF contained images, they should now be extracted as separate files (e.g., image-001.png) in this directory.")
            
    except ImportError:
        print("\nFATAL ERROR: The 'pymupdf4llm' library is not installed.")
        print("Please install it locally using: pip install pymupdf pymupdf4llm")
    except Exception as e:
        print(f"\nAn error occurred during extraction: {e}")