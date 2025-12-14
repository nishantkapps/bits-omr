"""
Answer Sheet Scanner for BITS Pilani Hyderabad
Extracts name, ID, marks per question, and total marks from scanned answer sheets.
"""

import cv2
import numpy as np
from PIL import Image
import pytesseract
import easyocr
import re
from typing import Dict, List, Optional, Tuple
import os


class AnswerSheetScanner:
    """Scanner for extracting information from answer sheet images."""
    
    def __init__(self, use_easyocr: bool = True):
        """
        Initialize the scanner.
        
        Args:
            use_easyocr: If True, use EasyOCR (better accuracy), else use Tesseract
        """
        self.use_easyocr = use_easyocr
        if use_easyocr:
            # Initialize EasyOCR reader (English)
            self.reader = easyocr.Reader(['en'], gpu=False)
        else:
            # Tesseract path (update if needed)
            # For Windows, you may need to set: pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'
            pass
    
    def preprocess_image(self, image_path: str) -> np.ndarray:
        """
        Preprocess the image for better OCR results.
        
        Args:
            image_path: Path to the image file
            
        Returns:
            Preprocessed image as numpy array
        """
        # Read image
        img = cv2.imread(image_path)
        if img is None:
            raise ValueError(f"Could not read image from {image_path}")
        
        # Convert to grayscale
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        
        # Apply denoising
        denoised = cv2.fastNlMeansDenoising(gray, None, 10, 7, 21)
        
        # Apply adaptive thresholding for better text extraction
        thresh = cv2.adaptiveThreshold(
            denoised, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, 
            cv2.THRESH_BINARY, 11, 2
        )
        
        # Optional: Apply morphological operations to clean up
        kernel = np.ones((1, 1), np.uint8)
        cleaned = cv2.morphologyEx(thresh, cv2.MORPH_CLOSE, kernel)
        
        return cleaned
    
    def extract_text_with_ocr(self, image: np.ndarray, region: Optional[Tuple[int, int, int, int]] = None) -> str:
        """
        Extract text from image using OCR.
        
        Args:
            image: Image array
            region: Optional (x, y, width, height) to crop region
            
        Returns:
            Extracted text
        """
        if region:
            x, y, w, h = region
            roi = image[y:y+h, x:x+w]
        else:
            roi = image
        
        if self.use_easyocr:
            results = self.reader.readtext(roi)
            text = ' '.join([result[1] for result in results])
        else:
            # Use Tesseract
            pil_image = Image.fromarray(roi)
            text = pytesseract.image_to_string(pil_image, config='--psm 6')
        
        return text.strip()
    
    def find_red_circle(self, image_path: str) -> Optional[Tuple[int, int, int, int]]:
        """
        Find the red circle containing total marks at the top of the page.
        
        Args:
            image_path: Path to the original image
            
        Returns:
            Bounding box (x, y, width, height) of the red circle region, or None
        """
        img = cv2.imread(image_path)
        if img is None:
            return None
        
        # Convert to HSV for better color detection
        hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
        
        # Define range for red color
        # Red wraps around 180, so we need two ranges
        lower_red1 = np.array([0, 50, 50])
        upper_red1 = np.array([10, 255, 255])
        lower_red2 = np.array([170, 50, 50])
        upper_red2 = np.array([180, 255, 255])
        
        # Create masks for red color
        mask1 = cv2.inRange(hsv, lower_red1, upper_red1)
        mask2 = cv2.inRange(hsv, lower_red2, upper_red2)
        red_mask = mask1 + mask2
        
        # Find contours
        contours, _ = cv2.findContours(red_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        
        # Look for circular/oval shapes in the top portion of the image
        top_region_height = img.shape[0] // 3  # Top third of the image
        circles = []
        
        for contour in contours:
            area = cv2.contourArea(contour)
            if area > 100:  # Filter small noise
                x, y, w, h = cv2.boundingRect(contour)
                # Check if it's in the top region
                if y < top_region_height:
                    # Check if it's roughly circular
                    aspect_ratio = w / h if h > 0 else 0
                    if 0.5 < aspect_ratio < 2.0:  # Roughly circular
                        circles.append((x, y, w, h))
        
        # Return the largest circle in the top region
        if circles:
            circles.sort(key=lambda c: c[2] * c[3], reverse=True)
            return circles[0]
        
        return None
    
    def extract_total_marks(self, image_path: str, preprocessed_img: np.ndarray) -> Optional[float]:
        """
        Extract total marks from the red circle at the top.
        
        Args:
            image_path: Path to original image
            preprocessed_img: Preprocessed image array
            
        Returns:
            Total marks as float, or None if not found
        """
        circle_region = self.find_red_circle(image_path)
        if circle_region:
            x, y, w, h = circle_region
            # Expand region slightly for better OCR
            x = max(0, x - 10)
            y = max(0, y - 10)
            w = min(preprocessed_img.shape[1] - x, w + 20)
            h = min(preprocessed_img.shape[0] - y, h + 20)
            
            text = self.extract_text_with_ocr(preprocessed_img, (x, y, w, h))
            # Extract numbers from text
            numbers = re.findall(r'\d+\.?\d*', text)
            if numbers:
                try:
                    return float(numbers[0])
                except ValueError:
                    pass
        
        # Fallback: search top region for numbers
        img_height = preprocessed_img.shape[0]
        top_region = preprocessed_img[0:img_height//3, :]
        text = self.extract_text_with_ocr(top_region)
        numbers = re.findall(r'\d+\.?\d*', text)
        if numbers:
            try:
                return float(numbers[0])
            except ValueError:
                pass
        
        return None
    
    def extract_name(self, preprocessed_img: np.ndarray) -> str:
        """
        Extract student name from the answer sheet.
        
        Args:
            preprocessed_img: Preprocessed image array
            
        Returns:
            Student name
        """
        # Name is typically in the top-left or top-center region
        img_height, img_width = preprocessed_img.shape
        # Search in top-left to top-center region
        name_region = preprocessed_img[0:img_height//4, 0:img_width//2]
        
        text = self.extract_text_with_ocr(name_region)
        
        # Look for patterns like "Name:", "NAME:", etc.
        name_patterns = [
            r'name\s*:?\s*([A-Za-z\s]+)',
            r'NAME\s*:?\s*([A-Za-z\s]+)',
            r'Name\s*:?\s*([A-Za-z\s]+)',
        ]
        
        for pattern in name_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                name = match.group(1).strip()
                # Clean up the name
                name = re.sub(r'\s+', ' ', name)
                return name
        
        # If no pattern found, try to extract first meaningful text line
        lines = [line.strip() for line in text.split('\n') if line.strip()]
        for line in lines:
            # Skip if it's just numbers or special chars
            if re.match(r'^[A-Za-z\s]{3,}', line):
                return line
        
        return ""
    
    def extract_id(self, preprocessed_img: np.ndarray) -> str:
        """
        Extract student ID from the answer sheet.
        
        Args:
            preprocessed_img: Preprocessed image array
            
        Returns:
            Student ID
        """
        # ID is typically near the name or in a specific field
        img_height, img_width = preprocessed_img.shape
        # Search in top region, slightly to the right of name
        id_region = preprocessed_img[0:img_height//3, img_width//3:img_width]
        
        text = self.extract_text_with_ocr(id_region)
        
        # Look for ID patterns
        id_patterns = [
            r'id\s*:?\s*([A-Z0-9]+)',
            r'ID\s*:?\s*([A-Z0-9]+)',
            r'roll\s*no\s*:?\s*([A-Z0-9]+)',
            r'ROLL\s*NO\s*:?\s*([A-Z0-9]+)',
            r'student\s*id\s*:?\s*([A-Z0-9]+)',
        ]
        
        for pattern in id_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                return match.group(1).strip()
        
        # Look for alphanumeric patterns that might be IDs
        # BITS IDs are typically like: 2020A1PS123H or similar
        id_candidates = re.findall(r'[A-Z0-9]{8,}', text)
        if id_candidates:
            return id_candidates[0]
        
        return ""
    
    def extract_marks_per_question(self, preprocessed_img: np.ndarray) -> Dict[int, Optional[float]]:
        """
        Extract marks for each question from the answer sheet.
        
        Args:
            preprocessed_img: Preprocessed image array
            
        Returns:
            Dictionary mapping question numbers to marks (None if blank)
        """
        marks = {}
        
        # Extract text from the main body of the answer sheet
        img_height, img_width = preprocessed_img.shape
        # Skip top region (name/ID) and focus on middle to bottom
        marks_region = preprocessed_img[img_height//4:, :]
        
        text = self.extract_text_with_ocr(marks_region)
        
        # Look for patterns like "Q1:", "Question 1:", "1.", etc. followed by marks
        # Pattern 1: Q1: 5, Q2: 10, etc.
        pattern1 = r'Q\s*(\d+)\s*:?\s*(\d+\.?\d*)'
        matches = re.findall(pattern1, text, re.IGNORECASE)
        for q_num, mark in matches:
            try:
                marks[int(q_num)] = float(mark)
            except ValueError:
                marks[int(q_num)] = None
        
        # Pattern 2: Question 1: 5, Question 2: 10, etc.
        pattern2 = r'question\s*(\d+)\s*:?\s*(\d+\.?\d*)'
        matches = re.findall(pattern2, text, re.IGNORECASE)
        for q_num, mark in matches:
            try:
                marks[int(q_num)] = float(mark)
            except ValueError:
                marks[int(q_num)] = None
        
        # Pattern 3: 1. 5, 2. 10, etc. (number followed by period and marks)
        pattern3 = r'(\d+)\.\s*(\d+\.?\d*)'
        matches = re.findall(pattern3, text)
        for q_num, mark in matches:
            q_num_int = int(q_num)
            # Only add if it's a reasonable question number (1-50) and not already found
            if 1 <= q_num_int <= 50 and q_num_int not in marks:
                try:
                    marks[q_num_int] = float(mark)
                except ValueError:
                    marks[q_num_int] = None
        
        # If no structured pattern found, try to find all numbers in sequence
        # This is a fallback method
        if not marks:
            # Look for table-like structure or list of numbers
            numbers = re.findall(r'\d+\.?\d*', text)
            # Try to identify question numbers and marks
            # This is heuristic and may need adjustment based on actual format
        
        return marks
    
    def scan_answer_sheet(self, image_path: str) -> Dict:
        """
        Main method to scan an answer sheet and extract all information.
        
        Args:
            image_path: Path to the scanned answer sheet image
            
        Returns:
            Dictionary containing:
                - name: Student name
                - id: Student ID
                - marks: Dictionary of question numbers to marks
                - total_marks: Total marks (from red circle)
        """
        if not os.path.exists(image_path):
            raise FileNotFoundError(f"Image file not found: {image_path}")
        
        # Preprocess image
        preprocessed_img = self.preprocess_image(image_path)
        
        # Extract information
        name = self.extract_name(preprocessed_img)
        student_id = self.extract_id(preprocessed_img)
        marks = self.extract_marks_per_question(preprocessed_img)
        total_marks = self.extract_total_marks(image_path, preprocessed_img)
        
        result = {
            'name': name,
            'id': student_id,
            'marks': marks,
            'total_marks': total_marks
        }
        
        return result


def main():
    """Example usage of the AnswerSheetScanner."""
    import sys
    
    if len(sys.argv) < 2:
        print("Usage: python answer_sheet_scanner.py <image_path>")
        print("Example: python answer_sheet_scanner.py answer_sheet.jpg")
        return
    
    image_path = sys.argv[1]
    
    # Initialize scanner (use EasyOCR for better accuracy)
    scanner = AnswerSheetScanner(use_easyocr=True)
    
    try:
        # Scan the answer sheet
        result = scanner.scan_answer_sheet(image_path)
        
        # Print results
        print("\n" + "="*50)
        print("ANSWER SHEET SCAN RESULTS")
        print("="*50)
        print(f"Name: {result['name']}")
        print(f"ID: {result['id']}")
        print(f"\nMarks per Question:")
        if result['marks']:
            for q_num in sorted(result['marks'].keys()):
                mark = result['marks'][q_num]
                mark_str = str(mark) if mark is not None else "Blank/0"
                print(f"  Q{q_num}: {mark_str}")
        else:
            print("  No marks found")
        print(f"\nTotal Marks: {result['total_marks'] if result['total_marks'] is not None else 'Not found'}")
        print("="*50)
        
        # Return result for programmatic use
        return result
        
    except Exception as e:
        print(f"Error scanning answer sheet: {str(e)}")
        import traceback
        traceback.print_exc()
        return None


if __name__ == "__main__":
    main()

