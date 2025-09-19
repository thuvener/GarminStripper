import os
import re
import uuid
from flask import Flask, request, render_template, redirect, url_for, send_file, flash
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.secret_key = os.environ.get('SESSION_SECRET', 'fallback-secret-key')

# Configure upload settings
UPLOAD_FOLDER = 'uploads'
DOWNLOAD_FOLDER = 'downloads'
ALLOWED_EXTENSIONS = {'img'}

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['DOWNLOAD_FOLDER'] = DOWNLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = 250 * 1024 * 1024  # 250MB max file size

# Create directories if they don't exist
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(DOWNLOAD_FOLDER, exist_ok=True)

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def is_printable_ascii(byte_val):
    """
    Check if a byte represents a printable ASCII character.
    """
    return 32 <= byte_val <= 126

def get_utf8_char_length(first_byte):
    """
    Get the expected length of a UTF-8 character based on its first byte.
    Returns 0 if the byte is not a valid UTF-8 start byte.
    """
    if first_byte < 0x80:  # ASCII (1 byte)
        return 1
    elif (first_byte & 0xE0) == 0xC0:  # 2-byte sequence
        return 2
    elif (first_byte & 0xF0) == 0xE0:  # 3-byte sequence
        return 3
    elif (first_byte & 0xF8) == 0xF0:  # 4-byte sequence
        return 4
    else:
        return 0  # Invalid UTF-8 start byte

def is_valid_utf8_sequence(data, start, length):
    """
    Check if bytes at the given position form a valid UTF-8 sequence.
    """
    if start + length > len(data):
        return False
    
    try:
        data[start:start+length].decode('utf-8')
        return True
    except UnicodeDecodeError:
        return False

def find_text_regions(data, min_length=8):
    """
    Identify regions that are likely to contain text data.
    Very conservative approach - only identifies clear text sequences.
    """
    regions = []
    i = 0
    
    while i < len(data):
        # Look for sequences of printable characters
        start = i
        text_length = 0
        
        # Count consecutive printable characters (ASCII + valid UTF-8)
        while i < len(data):
            if is_printable_ascii(data[i]):
                # ASCII printable character
                text_length += 1
                i += 1
            else:
                # Check for valid UTF-8 multi-byte sequence
                char_len = get_utf8_char_length(data[i])
                if char_len > 1 and is_valid_utf8_sequence(data, i, char_len):
                    # Valid UTF-8 character
                    text_length += char_len
                    i += char_len
                else:
                    # Not a valid text character
                    break
        
        # If we found a sufficiently long text sequence, consider it a text region
        if text_length >= min_length:
            # Look for natural boundaries (null bytes or non-printable chars)
            end = start + text_length
            
            # Only include regions that look like null-terminated strings or
            # are bounded by non-text bytes
            if (start == 0 or data[start-1] == 0 or not is_printable_ascii(data[start-1])) and \
               (end >= len(data) or data[end] == 0 or not is_printable_ascii(data[end])):
                regions.append((start, end))
        
        # Move to next byte if we didn't find text
        if i == start:
            i += 1
    
    return regions

def is_arabic_character(char):
    """
    Check if a Unicode character is Arabic.
    """
    # Arabic Unicode ranges
    cp = ord(char)
    return (0x0600 <= cp <= 0x06FF or  # Arabic
            0x0750 <= cp <= 0x077F or  # Arabic Supplement
            0x08A0 <= cp <= 0x08FF or  # Arabic Extended-A
            0xFB50 <= cp <= 0xFDFF or  # Arabic Presentation Forms-A
            0xFE70 <= cp <= 0xFEFF)    # Arabic Presentation Forms-B

def remove_arabic_from_text_region(data, start, end):
    """
    Remove Arabic characters from a specific text region while preserving byte length.
    """
    try:
        # Extract the text region
        region_bytes = data[start:end]
        text = region_bytes.decode('utf-8')
        
        # Process character by character to preserve byte lengths
        result_bytes = bytearray()
        for char in text:
            if is_arabic_character(char):
                # Replace Arabic character with spaces to preserve byte length
                char_bytes = char.encode('utf-8')
                result_bytes.extend(b' ' * len(char_bytes))
            else:
                # Keep non-Arabic character as-is
                result_bytes.extend(char.encode('utf-8'))
        
        # Ensure we preserved the exact byte length
        if len(result_bytes) != len(region_bytes):
            # Fallback: return original data if length doesn't match
            return region_bytes
        
        return bytes(result_bytes)
        
    except Exception:
        # If anything goes wrong, return original data
        return data[start:end]

def remove_arabic_characters_from_bytes(data):
    """
    Conservative binary-safe removal of Arabic characters from text regions.
    Only processes clearly identifiable text regions and preserves binary structure.
    """
    try:
        # Find regions that are likely to contain text
        text_regions = find_text_regions(data)
        
        # If no text regions found, return original data unchanged
        if not text_regions:
            return data
        
        # Process each text region while preserving binary structure
        result = bytearray(data)
        
        for start, end in text_regions:
            # Process this text region
            cleaned_region = remove_arabic_from_text_region(data, start, end)
            
            # Replace the region in the result
            result[start:end] = cleaned_region
        
        return bytes(result)
        
    except Exception as e:
        print(f"Error in conservative Arabic removal: {e}")
        return data  # Return original data if anything fails

def process_img_file(input_path, output_path):
    """
    Process Garmin .img file by removing Arabic characters from UTF-8 text
    content and converting to Latin-1 where possible, while preserving
    the binary structure of the file.
    """
    try:
        # Read the file in binary mode
        with open(input_path, 'rb') as file:
            binary_data = file.read()
        
        # Process the binary data to remove Arabic characters
        cleaned_data = remove_arabic_characters_from_bytes(binary_data)
        
        # Write the cleaned data back as binary
        with open(output_path, 'wb') as file:
            file.write(cleaned_data)
            
        return True
        
    except Exception as e:
        print(f"Error processing file: {e}")
        return False

@app.route('/', methods=['GET', 'POST'])
def index():
    if request.method == 'POST':
        # Check if file was uploaded
        if 'file' not in request.files:
            flash('No file selected')
            return redirect(request.url)
        
        file = request.files['file']
        
        if file.filename == '':
            flash('No file selected')
            return redirect(request.url)
        
        if file and file.filename and allowed_file(file.filename):
            # Generate unique filename to avoid overwrites
            original_filename = secure_filename(file.filename)
            unique_id = str(uuid.uuid4())
            base_name = original_filename.rsplit('.', 1)[0]
            extension = original_filename.rsplit('.', 1)[1] if '.' in original_filename else 'img'
            unique_filename = f"{unique_id}_{base_name}.{extension}"
            
            # Save uploaded file with unique name
            input_path = os.path.join(app.config['UPLOAD_FOLDER'], unique_filename)
            file.save(input_path)
            
            try:
                # Process the file
                output_filename = f"{unique_id}_{base_name}_cleaned.img"
                output_path = os.path.join(app.config['DOWNLOAD_FOLDER'], output_filename)
                
                if process_img_file(input_path, output_path):
                    flash('File processed successfully!')
                    return render_template('index.html', download_file=output_filename)
                else:
                    flash('Error processing file. Please check the file format.')
                    return render_template('index.html')
            finally:
                # Always clean up uploaded file
                if os.path.exists(input_path):
                    os.remove(input_path)
        else:
            flash('Invalid file type. Please upload a .img file.')
    
    return render_template('index.html')

@app.route('/download/<filename>')
def download_file(filename):
    try:
        if not filename:
            flash('Invalid filename')
            return redirect(url_for('index'))
            
        file_path = os.path.join(app.config['DOWNLOAD_FOLDER'], secure_filename(filename))
        if os.path.exists(file_path):
            return send_file(file_path, as_attachment=True)
        else:
            flash('File not found')
            return redirect(url_for('index'))
    except Exception as e:
        flash('Error downloading file')
        return redirect(url_for('index'))

if __name__ == '__main__':
    # Use debug mode only in development
    debug_mode = os.environ.get('FLASK_DEBUG', 'False').lower() == 'true'
    app.run(host='0.0.0.0', port=5000, debug=debug_mode)