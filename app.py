import os
import json
import csv
import re
import datetime
from pathlib import Path
import numpy as np
import torch
from PIL import Image
import faiss
import pandas as pd
import unidecode
from flask import Flask, request, jsonify, render_template, send_from_directory, Markup
from transformers import CLIPProcessor, CLIPModel
from deep_translator import GoogleTranslator

def log_search(search_type, query, num_results=0, success=True, error_message=None):
    """
    Log search activity to log_search.json
    Args:
        search_type: 'text', 'image', or 'file'
        query: search query or image filename
        num_results: number of results found
        success: whether the search was successful
        error_message: error message if search failed
    """
    log_file = 'log_search.json'
    
    # Create log entry
    log_entry = {
        'timestamp': datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        'search_type': search_type,
        'query': query,
        'num_results': num_results,
        'success': success,
        'error': error_message
    }
    
    try:
        # Load existing logs
        if os.path.exists(log_file):
            with open(log_file, 'r', encoding='utf-8') as f:
                logs = json.load(f)
        else:
            logs = []
            
        # Add new entry
        logs.append(log_entry)
        
        # Save updated logs
        with open(log_file, 'w', encoding='utf-8') as f:
            json.dump(logs, f, ensure_ascii=False, indent=2)
    except Exception as e:
        print(f"Error writing to search log: {str(e)}")  # Print but don't raise to avoid affecting search functionality

app = Flask(__name__)

# Global variables to store models and data
clip_model = None
clip_processor = None
faiss_index = None
image_paths = None

def load_models():
    """
    Load CLIP model, FAISS index and image paths
    """
    global clip_model, clip_processor, faiss_index, image_paths
    
    print("Loading CLIP model...")
    clip_model = CLIPModel.from_pretrained("openai/clip-vit-base-patch32")
    clip_processor = CLIPProcessor.from_pretrained("openai/clip-vit-base-patch32")
    
    print("Loading FAISS index...")
    faiss_index = faiss.read_index("faiss_clip.index")
    
    print("Loading image paths...")
    with open("image_paths.txt", "r", encoding="utf-8") as f:
        image_paths = f.read().splitlines()
    
    print("All models and data loaded!")

def encode_text(text):
    """
    Encode text query using CLIP text encoder
    """
    inputs = clip_processor(text=text, return_tensors="pt", padding=True)
    text_features = clip_model.get_text_features(**inputs)
    return text_features.detach().numpy()

def encode_image(image):
    """
    Encode image using CLIP image encoder
    """
    inputs = clip_processor(images=image, return_tensors="pt", padding=True)
    image_features = clip_model.get_image_features(**inputs)
    return image_features.detach().numpy()

def search_features(features, top_k=100):
    """
    Search similar images in FAISS index and sort by score
    """
    # Search in index - FAISS uses L2 distance, smaller is better
    distances, indices = faiss_index.search(features.astype('float32'), top_k)
    
    # Get corresponding image paths and convert distances to similarity scores
    results = []
    for idx, distance in zip(indices[0], distances[0]):
        # Get the full path from our saved paths
        full_path = image_paths[idx]
        # Extract just the relative path part (e.g., "L21_V001/001.jpg")
        rel_path = '/'.join(full_path.split(os.sep)[-2:])
        # Convert L2 distance to similarity score (closer = higher score)
        similarity_score = 1.0 / (1.0 + distance)  # Convert distance to similarity
        results.append({
            'path': rel_path,
            'score': float(similarity_score)
        })
    
    # Sort by score in descending order (highest scores first)
    results.sort(key=lambda x: x['score'], reverse=True)
    
    return results

@app.route('/')
def index():
    # Lấy số trang từ query parameter, mặc định là 1
    page = request.args.get('page', 1, type=int)
    if page < 1:
        page = 1

    # Load models nếu chưa được load
    if clip_model is None:
        load_models()
        
    # Get first 100 images to show
    images_dir = Path('images')
    example_images = []
    total_images = 0
    
    # Lặp qua tất cả video folders
    for video_dir in sorted(images_dir.glob('*')):
        if video_dir.is_dir():
            # Lấy tất cả ảnh trong mỗi video folder và sắp xếp
            images = sorted(video_dir.glob('*.jpg'))
            for img in images:
                if total_images >= 100:  # Dừng khi đủ 100 ảnh
                    break
                rel_path = '/'.join(img.parts[-2:])  # Get "L21_V001/001.jpg" format
                example_images.append(rel_path)
                total_images += 1
                
        if total_images >= 100:  # Dừng khi đủ 100 ảnh
            break
        
    return render_template('index.html',
                         current_page=page,
                         total_pages=1,  # Set to 1 since we're not using pagination for search results
                         images=example_images)  # Show some example images

@app.route('/search_text', methods=['POST'])
def search_text():
    # Load models if not loaded
    if clip_model is None:
        load_models()
        
    query = request.form.get('query', '')
    if not query:
        log_search('text', '', success=False, error_message='No query provided')
        return jsonify({'error': 'No query provided'})
    
    # Translate Vietnamese to English if needed
    original_query = query
    if any('\u0080' <= c <= '\uFFFF' for c in query):
        translator = GoogleTranslator(source='vi', target='en')
        query = translator.translate(query)
    
    try:
        # Encode text query
        text_features = encode_text(query)
        
        # Search similar images
        results = search_features(text_features)
        
        # Log successful search
        log_search('text', original_query, num_results=len(results))
        
        return jsonify(results)
    except Exception as e:
        error_msg = str(e)
        print(f"Error in text search: {error_msg}")
        log_search('text', original_query, success=False, error_message=error_msg)
        return jsonify({'error': error_msg}), 500

@app.route('/search_asr', methods=['POST'])
def search_asr():
    query = request.form.get('query', '').strip()
    if not query:
        log_search('asr', '', success=False, error_message='Không có query')
        return jsonify({'success': False, 'message': 'Vui lòng nhập từ khóa tìm kiếm'})

    try:
        # Read ASR CSV file
        asr_path = os.path.join(os.path.dirname(__file__), 'ASR', 'asr.csv')
        asr_df = pd.read_csv(asr_path)
        
        # Case-insensitive search for exact words
        # Add word boundaries to ensure we match whole words only
        pattern = r'\b' + re.escape(query.lower()) + r'\b'
        # Use str.contains with regex enabled
        mask = asr_df['text'].str.lower().str.contains(pattern, regex=True, na=False)
        matches = asr_df[mask]
        
        results = []
        for _, row in matches.iterrows():
            video_id = row['ID'].strip('"')  # Remove quotes if present
            pts_start = row['pts_start']
            pts_end = row['pts_end']
            text = row['text'].strip('"')  # Remove quotes if present
            
            # Get frame numbers in the time range
            frame_numbers = get_frames_in_range(video_id, pts_start, pts_end)
            
            # Generate image paths
            image_paths = [f"{video_id}/{num:03d}.jpg" for num in frame_numbers]
            
            # Create result object with highlighted text
            result = {
                'video_id': video_id,
                'pts_start': pts_start,
                'pts_end': pts_end,
                'text': Markup(highlight_keyword(text, query)),  # Mark as safe HTML
                'images': image_paths
            }
            results.append(result)
        
        log_search('asr', query, num_results=len(results))
        return jsonify({'success': True, 'results': results})
        
    except Exception as e:
        error_msg = str(e)
        print(f"Error in ASR search: {error_msg}")
        log_search('asr', query, success=False, error_message=error_msg)
        return jsonify({'success': False, 'message': f'Lỗi tìm kiếm: {error_msg}'})

@app.route('/search_image', methods=['POST'])
def search_image():
    # Load models if not loaded
    if clip_model is None:
        load_models()
        
    if 'image' not in request.files:
        log_search('image', '', success=False, error_message='No image provided')
        return jsonify({'error': 'No image provided'})
    
    file = request.files['image']
    if not file:
        log_search('image', '', success=False, error_message='Empty file')
        return jsonify({'error': 'Empty file'})
    
    try:
        # Open and encode image
        image = Image.open(file.stream)
        image_features = encode_image(image)
        
        # Search similar images
        results = search_features(image_features)
        
        # Log successful search
        log_search('image', file.filename, num_results=len(results))
        
        return jsonify(results)
        
    except Exception as e:
        error_msg = str(e)
        print(f"Error in image search: {error_msg}")
        log_search('image', file.filename if file else '', success=False, error_message=error_msg)
        return jsonify({'error': error_msg}), 500

@app.route('/image/<path:filename>')
def serve_image(filename):
    base_dir = os.path.abspath(os.path.dirname(__file__))
    # Debug log
    print(f"Serving image: {filename}")
    print(f"Full path: {os.path.join(base_dir, 'images', filename)}")
    try:
        return send_from_directory(os.path.join(base_dir, 'images'), filename)
    except Exception as e:
        print(f"Error serving image {filename}: {str(e)}")
        return f"Error: {str(e)}", 404

@app.route('/api/video-info/<video_id>')
def get_video_info(video_id):
    base_dir = os.path.abspath(os.path.dirname(__file__))
    # Remove any .jpg extension if present
    video_id = video_id.split('.')[0]
    json_path = os.path.join(base_dir, 'database', 'media-info', f'{video_id}.json')
    
    print(f"Looking for video info at: {json_path}")  # Debug log
    print(f"Files in media-info:", os.listdir(os.path.join(base_dir, 'database', 'media-info')))  # Debug available files
    
    try:
        with open(json_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
            print(f"Found video info for {video_id}")  # Debug log
            return jsonify(data)
    except FileNotFoundError:
        print(f"Video info not found for ID: {video_id}")  # Debug log
        return jsonify({'error': f'Video info not found for {video_id}'}), 404
    except Exception as e:
        print(f"Error reading video info: {str(e)}")  # Debug log
        return jsonify({'error': str(e)}), 500

@app.route('/api/frame-time/<video_id>/<frame_number>')
def get_frame_time(video_id, frame_number):
    base_dir = os.path.abspath(os.path.dirname(__file__))
    csv_path = os.path.join(base_dir, 'database', 'map-keyframes', f'{video_id}.csv')
    frame_num = int(frame_number)
    
    print(f"Looking for frame time at: {csv_path} for frame {frame_num}")  # Debug log
    
    try:
        with open(csv_path, 'r', newline='') as f:
            reader = csv.DictReader(f)
            for row in reader:
                if int(float(row['n'])) == frame_num:
                    time = float(row['pts_time'])
                    print(f"Found frame time: {time}")  # Debug log
                    return jsonify({'pts_time': time})
                    
        print(f"Frame {frame_num} not found in {video_id}")  # Debug log
        return jsonify({'error': 'Frame not found'}), 404
            
    except FileNotFoundError:
        print(f"Frame data file not found for {video_id}")  # Debug log
        return jsonify({'error': 'Frame data not found'}), 404
    except Exception as e:
        print(f"Error reading frame data: {str(e)}")  # Debug log
        return jsonify({'error': str(e)}), 500

def get_frames_in_range(video_id, pts_start, pts_end):
    """
    Get frame numbers in the given time range from map-keyframes CSV
    """
    base_dir = os.path.abspath(os.path.dirname(__file__))
    csv_path = os.path.join(base_dir, 'database', 'map-keyframes', f'{video_id}.csv')
    
    print(f"Looking for frames in {csv_path}")
    print(f"Time range: {pts_start} - {pts_end}")
    
    try:
        # Read CSV file and print first few rows for debugging
        df = pd.read_csv(csv_path)
        print(f"CSV head:\n{df.head()}")
        
        # Convert pts_start and pts_end to float
        pts_start = float(pts_start)
        pts_end = float(pts_end)
        
        # Filter frames between pts_start and pts_end
        mask = (df['pts_time'] >= pts_start) & (df['pts_time'] <= pts_end)
        frames = df[mask]['n'].astype(int).tolist()
        
        print(f"Found frames: {frames}")
        return frames
    except Exception as e:
        print(f"Error reading map-keyframes CSV for {video_id}: {str(e)}")
        return []

def highlight_keyword(text, keyword):
    """
    Highlight the keyword in text with HTML span
    """
    if not keyword:
        return text
    # Case insensitive replacement, preserving original case
    pattern = keyword.lower()
    text_lower = text.lower()
    if pattern in text_lower:
        start = text_lower.find(pattern)
        end = start + len(pattern)
        original_keyword = text[start:end]
        return text.replace(original_keyword, f'<span class="highlight">{original_keyword}</span>')
    return text

@app.route('/search')
def search():
    query = request.args.get('query', '')
    if not query:
        log_search('file', '', success=False, error_message='Không có query')
        return jsonify({'success': False, 'message': 'Không có query'})

    print(f"Searching for file: {query}")  # Debug log
    original_query = query

    # Remove .jpg extension if present
    if query.endswith('.jpg'):
        query = query[:-4]

    # Get base directory and image path
    base_dir = os.path.abspath(os.path.dirname(__file__))
    image_path = os.path.join(base_dir, 'images', f"{query}.jpg")

    print(f"Looking for image at: {image_path}")  # Debug log

    # Check if image exists
    if os.path.exists(image_path):
        # Return relative path for the image
        rel_path = f"{query}.jpg"
        print(f"Found image: {rel_path}")  # Debug log
        log_search('file', original_query, num_results=1)
        return jsonify({'success': True, 'image': rel_path})
    else:
        print(f"Image not found: {image_path}")  # Debug log
        log_search('file', original_query, success=False, error_message='Không tìm thấy ảnh')
        return jsonify({'success': False, 'message': 'Không tìm thấy ảnh'})

def normalize_text(text):
    """
    Normalize text by:
    1. Converting to lowercase
    2. Removing diacritics (Vietnamese accents)
    3. Removing quotes
    """
    # Convert to string in case we get a float/int
    text = str(text).lower()
    # Remove quotes
    text = text.replace('"', '')
    # Remove diacritics
    text = unidecode.unidecode(text)
    return text.strip()

def highlight_search_text(text, query):
    """
    Highlight only the search query in the text, case-insensitive
    and independent of diacritics
    """
    # Remove quotes from display text
    display_text = text.replace('"', '')
    
    # Normalize both text and query for comparison
    normalized_text = normalize_text(display_text)
    normalized_query = normalize_text(query)
    
    # Find all occurrences of the normalized query in normalized text
    matches = []
    start = 0
    while True:
        pos = normalized_text.find(normalized_query, start)
        if pos == -1:
            break
        matches.append((pos, pos + len(normalized_query)))
        start = pos + 1
    
    # Highlight each occurrence in the original text
    if not matches:
        return display_text
        
    # Sort matches in reverse order to avoid offset issues when replacing
    matches.sort(reverse=True)
    
    result = display_text
    for start, end in matches:
        # Get the exact original text that matched
        original_match = display_text[start:end]
        # Replace with highlighted version
        result = (
            result[:start] + 
            f'<span class="highlight">{original_match}</span>' + 
            result[end:]
        )
    
    return result

@app.route('/search_ocr', methods=['POST'])
def search_ocr():
    query = request.form.get('query', '').strip()
    if not query:
        log_search('ocr', '', success=False, error_message='Không có query')
        return jsonify({'success': False, 'message': 'Vui lòng nhập từ khóa tìm kiếm'})

    try:
        # Read OCR CSV file
        ocr_path = os.path.join(os.path.dirname(__file__), 'OCR', 'ocr.csv')
        
        # Read CSV with specific dtypes to avoid conversion issues
        ocr_df = pd.read_csv(ocr_path, dtype={
            'ID': str,
            'n': str,
            'text': str
        })
        
        # Normalize query
        normalized_query = normalize_text(query)
        
        # Create normalized text column for searching
        ocr_df['normalized_text'] = ocr_df['text'].apply(normalize_text)
        
        # Search for the normalized query in normalized text
        mask = ocr_df['normalized_text'].str.contains(normalized_query, case=False, na=False)
        matches = ocr_df[mask]
        
        results = []
        for _, row in matches.iterrows():
            video_id = row['ID'].strip()
            frame_number = row['n'].strip().zfill(3)  # Ensure 3 digits
            text = row['text'].replace('"', '').strip()
            
            # Create result object with highlighted search term
            highlighted_text = highlight_search_text(text, query)
            result = {
                'video_id': video_id,
                'frame_number': frame_number,
                'text': Markup(highlighted_text),
                'image_path': f"{video_id}/{frame_number}.jpg"
            }
            results.append(result)
        
        # Log the search
        log_search('ocr', query, num_results=len(results))
        
        return jsonify({
            'success': True,
            'results': results
        })
        
    except Exception as e:
        error_msg = str(e)
        print(f"Error in OCR search: {error_msg}")
        log_search('ocr', query, success=False, error_message=error_msg)
        return jsonify({'success': False, 'message': f'Lỗi tìm kiếm: {error_msg}'})

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
