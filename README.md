# BITS OMR - Answer Sheet Scanner

A software suite for scanning exam papers, evaluating answers, scoring, and capturing marks for paper-based exams at BITS Pilani Hyderabad.

## Features

The answer sheet scanner can extract:
- **Student Name**: Extracted from the top region of the answer sheet
- **Student ID**: Extracted from the identification field
- **Marks per Question**: Extracted for each question on the answer sheet
- **Total Marks**: Extracted from the red circle at the top of the page

## Installation

1. Install Python dependencies:
```bash
pip install -r requirements.txt
```

2. For EasyOCR (recommended):
   - EasyOCR will automatically download required models on first use
   - No additional setup needed

3. For Tesseract OCR (alternative):
   - Windows: Download and install from [GitHub](https://github.com/UB-Mannheim/tesseract/wiki)
   - Set the path in the code if needed:
     ```python
     pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'
     ```

## Usage

### Command Line

```bash
python answer_sheet_scanner.py <path_to_image>
```

Example:
```bash
python answer_sheet_scanner.py scanned_answer_sheet.jpg
```

### Python Code

```python
from answer_sheet_scanner import AnswerSheetScanner

# Initialize scanner
scanner = AnswerSheetScanner(use_easyocr=True)

# Scan the answer sheet
result = scanner.scan_answer_sheet("scanned_answer_sheet.jpg")

# Access results
print(f"Name: {result['name']}")
print(f"ID: {result['id']}")
print(f"Marks: {result['marks']}")
print(f"Total: {result['total_marks']}")
```

## Output Format

The scanner returns a dictionary with the following structure:

```python
{
    'name': 'Student Name',
    'id': '2020A1PS123H',
    'marks': {
        1: 5.0,
        2: 10.0,
        3: None,  # Blank/zero marks
        4: 7.5
    },
    'total_marks': 22.5
}
```

## Notes

- Blank marks are represented as `None` in the marks dictionary
- The scanner uses image preprocessing to improve OCR accuracy
- Red circle detection is used to locate total marks at the top
- The scanner handles various formats of question numbering (Q1, Question 1, 1., etc.)

## Troubleshooting

1. **Poor OCR accuracy**: 
   - Ensure the scanned image is clear and high resolution
   - Try adjusting image preprocessing parameters
   - Use EasyOCR for better accuracy (default)

2. **Missing fields**:
   - Check that the image format matches expected layout
   - Verify image quality and orientation
   - Adjust region detection parameters if needed

3. **Red circle not detected**:
   - Ensure the circle is clearly marked in red
   - Check image color quality
   - The scanner will fallback to searching the top region

## Next Steps

This is the first component of the BITS OMR suite. Future components will include:
- Answer evaluation
- Automated scoring
- Report generation
- Database integration

