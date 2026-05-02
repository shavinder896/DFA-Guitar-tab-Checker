# ocr_engine.py
import cv2
import pytesseract

class OCRProcessor:
    def __init__(self, tesseract_path):
        # Set path explicitly
        pytesseract.pytesseract.tesseract_cmd = tesseract_path
        # Whitelist ensures we don't read "Guitar" as text, only tab chars
        self.config = r'-c tessedit_char_whitelist="0123456789hpbrv/\\-|eBGDAE \n" --psm 6'

    def process_image(self, image_path):
        img = cv2.imread(image_path)
        if img is None:
            raise ValueError(f"Could not open image: {image_path}")

        # 1. Grayscale
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        
        # 2. Thresholding (Strict Black & White)
        _, thresh = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY | cv2.THRESH_OTSU)

        # 3. AUTO-CROP (Remove the "TAB" header on the left)
        # We slice the image array. [row_start:row_end, col_start:col_end]
        height, width = thresh.shape
        crop_start = int(width * 0.25) 
        cropped_img = thresh[:, crop_start:]

        # 4. Save Debug View (Check this to ensure we didn't cut off notes!)
        cv2.imwrite("debug_view.png", cropped_img) 
        print("Saved 'debug_view.png' - Header should be gone now.")

        # 5. Run OCR with PSM 6 (Single Block)
        # We went back to PSM 6 because the crop fixes the layout confusion.
        custom_config = r'--psm 6 -c tessedit_char_whitelist="0123456789hpbrv/\\-|eBGDAE \n"'
        
        raw_text = pytesseract.image_to_string(cropped_img, config=custom_config)
        return raw_text
