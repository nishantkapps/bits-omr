"""
Example usage of the Answer Sheet Scanner
"""

from answer_sheet_scanner import AnswerSheetScanner
import json

def example_scan():
    """Example of scanning an answer sheet."""
    
    # Path to your scanned answer sheet image
    image_path = "answer_sheet.jpg"  # Update this path
    
    # Initialize scanner with EasyOCR (better accuracy)
    scanner = AnswerSheetScanner(use_easyocr=True)
    
    try:
        # Scan the answer sheet
        print("Scanning answer sheet...")
        result = scanner.scan_answer_sheet(image_path)
        
        # Display results
        print("\n" + "="*60)
        print("SCAN RESULTS")
        print("="*60)
        print(f"\nStudent Name: {result['name']}")
        print(f"Student ID: {result['id']}")
        
        print(f"\nMarks per Question:")
        if result['marks']:
            for q_num in sorted(result['marks'].keys()):
                mark = result['marks'][q_num]
                if mark is not None:
                    print(f"  Question {q_num}: {mark} marks")
                else:
                    print(f"  Question {q_num}: Blank/0")
        else:
            print("  No marks found")
        
        print(f"\nTotal Marks: {result['total_marks'] if result['total_marks'] is not None else 'Not found'}")
        print("="*60)
        
        # Save results to JSON
        output_file = "scan_results.json"
        with open(output_file, 'w') as f:
            json.dump(result, f, indent=2)
        print(f"\nResults saved to {output_file}")
        
        return result
        
    except FileNotFoundError:
        print(f"Error: Image file not found at '{image_path}'")
        print("Please update the image_path variable with the correct path to your scanned answer sheet.")
    except Exception as e:
        print(f"Error: {str(e)}")
        import traceback
        traceback.print_exc()
        return None


if __name__ == "__main__":
    example_scan()

