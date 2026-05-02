# main.py
from dfa import TablatureDFA
from music_theory import MusicEngine
from ocr_engine import OCRProcessor
import re

# UPDATE THIS PATH FOR YOUR PC
TESSERACT_PATH = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

def main():
    print("--- GUITAR TAB RECOGNIZER v1.1 ---")
    
    ocr = OCRProcessor(TESSERACT_PATH)
    dfa = TablatureDFA()
    theory = MusicEngine()
    
    img_path = input("Enter path to tab image (e.g., tab.png): ").strip().strip('"')
    
    try:
        print("\n[1] Scanning Image...")
        raw_text = ocr.process_image(img_path)
        print("Raw OCR Output:\n", raw_text)
        
        print("\n[2] Running Smart Cleanup & DFA...")
        clean_lines = []
        
        # Split into lines
        raw_lines = raw_text.split('\n')
        
        for line in raw_lines:
            line = line.strip()
            
            # FILTER 1: Must contain at least one number
            # This kills the "p\|pp|ppe" noise lines immediately
            if not any(char.isdigit() for char in line):
                continue
            
            # FILTER 2: Restore Dashes
            # If Tesseract saw "3 5", we make it "3-5"
            line_with_dashes = line.replace(' ', '-')
            
            # FILTER 3: Remove Garbage at the start (like "repe 3...")
            # We look for the first digit and cut everything before it
            match = re.search(r'\d', line_with_dashes)
            if match:
                start_index = match.start()
                # Keep a few chars before the first number just in case (like "G|--")
                # But if it's junk like "repe", we'll likely cut it closer.
                # Simplest approach: Just take the substring from the first number-2
                safe_start = max(0, start_index - 2)
                cleaned_line = line_with_dashes[safe_start:]
            else:
                cleaned_line = line_with_dashes

            # Run DFA Validation
            valid_tab_line = dfa.clean_and_validate(cleaned_line)
            clean_lines.append(valid_tab_line)
        
        clean_block = "\n".join(clean_lines)
        print("Corrected Tab Block:\n", clean_block)
        
        print("\n[3] Analyzing Music Theory...")
        notes = theory.analyze_block(clean_block)
        scales = theory.identify_scale(notes)
        
        # Print detected notes nicely
        note_names = sorted([theory.notes_map[n] for n in notes])
        print(f"Notes Detected: {note_names}")
        print(f"Likely Scales: {scales}")

    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    main()
