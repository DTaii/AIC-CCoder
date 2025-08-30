import os
import numpy as np
import faiss
from pathlib import Path

def load_features():
    """
    Load all .npy feature files and their corresponding image paths
    """
    features_dir = Path("database/clip-features-32")
    images_dir = Path("images")
    
    # Lists to store features and image paths
    all_features = []
    all_image_paths = []
    
    # Load all .npy files
    for npy_file in sorted(features_dir.glob("*.npy")):
        # Get video name (e.g., L21_V001)
        video_name = npy_file.stem
        
        # Load feature vectors
        feature_vectors = np.load(npy_file)
        num_frames = feature_vectors.shape[0]
        
        # Get corresponding image paths
        video_img_dir = images_dir / video_name
        if not video_img_dir.exists():
            print(f"Warning: Image directory {video_img_dir} not found")
            continue
            
        # Get image paths in sorted order
        img_paths = sorted(
            [str(p) for p in video_img_dir.glob("*.jpg")],
            key=lambda x: int(Path(x).stem)
        )[:num_frames]  # Limit to number of feature vectors
        
        if len(img_paths) != num_frames:
            print(f"Warning: Mismatch between features ({num_frames}) and images ({len(img_paths)}) for {video_name}")
            continue
            
        # Add to main lists
        all_features.append(feature_vectors)
        all_image_paths.extend(img_paths)
    
    # Concatenate all features
    all_features = np.concatenate(all_features, axis=0)
    
    return all_features, all_image_paths

def build_index(features):
    """
    Build FAISS index from feature vectors
    """
    dimension = features.shape[1]  # Should be 32 as per directory name
    
    # Initialize FAISS index
    # Using L2 distance and flat index for exact search
    index = faiss.IndexFlatL2(dimension)
    
    # Add vectors to index
    index.add(features.astype('float32'))
    
    return index

def main():
    print("Loading feature vectors and mapping image paths...")
    features, image_paths = load_features()
    
    print(f"Total vectors: {len(features)}")
    print(f"Feature dimension: {features.shape[1]}")
    print(f"Total images: {len(image_paths)}")
    
    print("\nBuilding FAISS index...")
    index = build_index(features)
    
    print("\nSaving index and image paths...")
    # Save FAISS index
    faiss.write_index(index, "faiss_clip.index")
    
    # Save image paths
    with open("image_paths.txt", "w", encoding="utf-8") as f:
        f.write("\n".join(image_paths))
    
    print("Done! Index and paths have been saved.")

if __name__ == "__main__":
    main()
