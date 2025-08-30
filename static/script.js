// Format path function
function formatPath(input) {
    // Remove multiple spaces and trim
    const parts = input
        .trim()
        .replace(/\s+/g, ' ')
        .split(' ')
        .filter(part => part);
    
    // If we have exactly 3 parts (L01 V001 001)
    if (parts.length === 3) {
        // Create the format L01_V001/001
        let formatted = `${parts[0]}_${parts[1]}/${parts[2]}`;
        // Make sure V is uppercase
        return formatted.replace(/v/i, 'V');
    }
    
    // If input doesn't match expected format, return as is
    return input;
}

// Toast function
function showToast(message, type = 'success', duration = 2000) {
    // Create toast if it doesn't exist
    let toast = document.querySelector('.toast');
    if (!toast) {
        toast = document.createElement('div');
        toast.className = 'toast';
        document.body.appendChild(toast);
    }
    
    // Remove existing classes
    toast.classList.remove('show', 'success', 'error');
    
    // Set message and show toast with type
    toast.textContent = message;
    toast.classList.add('show', type);
    
    // Hide toast after duration
    setTimeout(() => {
        toast.classList.add('hiding');
        setTimeout(() => {
            toast.classList.remove('show', 'hiding');
        }, 500);
    }, 2000);
}

// Slider functionality
document.addEventListener('DOMContentLoaded', function() {
    // Handle button clicks (Watch and IR)
    document.addEventListener('click', async function(e) {
        // Handle IR button clicks
        if (e.target.classList.contains('ir-btn')) {
            const imageContainer = e.target.closest('.image-container');
            const imgElement = imageContainer.querySelector('img');
            const imgSrc = imgElement.getAttribute('src');
            
            try {
                // Convert image to File object
                const response = await fetch(imgSrc);
                const blob = await response.blob();
                const file = new File([blob], 'search.jpg', { type: 'image/jpeg' });
                
                // Create FormData and append file
                const formData = new FormData();
                formData.append('image', file);
                
                // Call image search API
                const searchResponse = await fetch('/search_image', {
                    method: 'POST',
                    body: formData
                });
                
                if (!searchResponse.ok) throw new Error('Image search failed');
                
                const results = await searchResponse.json();
                updateImageGrid(results);
                showToast('Found ' + results.length + ' similar images');
                
            } catch (error) {
                showToast(error.message, 'error');
            }
        }
        
        // Handle watch button clicks
        if (e.target.classList.contains('watch-btn')) {
            const imageContainer = e.target.closest('.image-container');
            const imageFilename = imageContainer.querySelector('.image-filename').textContent;
            console.log('Image filename:', imageFilename);  // Debug log
            
            const [videoId, frame] = imageFilename.split('/');
            console.log('Video ID:', videoId);  // Debug log
            console.log('Frame:', frame);  // Debug log
            
            const frameNumber = parseInt(frame.split('.')[0]);  // Remove .jpg extension
            console.log('Frame number:', frameNumber);  // Debug log
            
            try {
                // Get video info (contains watch_url)
                const videoInfoResponse = await fetch(`/api/video-info/${videoId}`);
                if (!videoInfoResponse.ok) throw new Error('Could not get video info');
                const videoInfo = await videoInfoResponse.json();
                
                // Get frame timestamp
                const frameTimeResponse = await fetch(`/api/frame-time/${videoId}/${frameNumber}`);
                if (!frameTimeResponse.ok) throw new Error('Could not get frame timestamp');
                const frameTime = await frameTimeResponse.json();
                
                // Construct YouTube URL with timestamp
                const youtubeUrl = `${videoInfo.watch_url}&t=${Math.floor(frameTime.pts_time)}s`;
                
                // Open in new tab
                window.open(youtubeUrl, '_blank');
            } catch (error) {
                showToast(error.message, 'error');
            }
        }
    });

    const slider = document.getElementById('value-slider');
    const sliderValue = document.getElementById('slider-value');
    const imageGrid = document.querySelector('.image-grid');

    // Update grid columns based on slider value
    function updateGridColumns() {
        const columns = slider.value;
        sliderValue.textContent = columns;
        
        // Remove all grid classes first
        imageGrid.classList.remove('grid-3-columns', 'grid-4-columns', 'grid-5-columns');
        
        // Add the appropriate class
        imageGrid.classList.add(`grid-${columns}-columns`);
    }

    // Update on slider change
    slider.addEventListener('input', updateGridColumns);
    slider.addEventListener('change', updateGridColumns);
    
    // Set initial grid layout
    updateGridColumns();
    
    // Handle OCR search
    const ocrSearch = document.getElementById('ocr-search');
    const ocrSearchBtn = ocrSearch.nextElementSibling;
    
    ocrSearchBtn.addEventListener('click', async () => {
        const query = ocrSearch.value.trim();
        if (!query) {
            showToast('Vui lòng nhập từ khóa tìm kiếm', 'error');
            return;
        }

        try {
            const formData = new FormData();
            formData.append('query', query);

            const response = await fetch('/search_ocr', {
                method: 'POST',
                body: formData
            });

            if (!response.ok) throw new Error('Search failed');

            const data = await response.json();
            
            if (!data.success) {
                showToast(data.message, 'error');
                return;
            }

            const imageGrid = document.querySelector('.image-grid');
            // Clear previous results
            imageGrid.innerHTML = '';

            // Add a header for OCR results
            const separator = document.createElement('div');
            separator.className = 'search-results-separator';
            separator.style.gridColumn = '1 / -1';
            separator.style.padding = '10px';
            separator.style.margin = '10px 0';
            separator.style.backgroundColor = '#f0f0f0';
            separator.style.borderRadius = '5px';
            separator.textContent = `Kết quả OCR Search (${data.results.length} kết quả):`;
            imageGrid.appendChild(separator);

            // Add results
            data.results.forEach(result => {
                // Add text container
                const textContainer = document.createElement('div');
                textContainer.className = 'ocr-result';
                textContainer.style.gridColumn = '1 / -1';
                textContainer.style.padding = '10px';
                textContainer.style.margin = '5px 0';
                textContainer.style.backgroundColor = '#f5f5f5';
                textContainer.style.borderRadius = '5px';
                textContainer.innerHTML = `
                    <div><strong>Text:</strong> ${result.text}</div>
                    <div><small>File: ${result.video_id}/${result.frame_number}</small></div>
                `;
                imageGrid.appendChild(textContainer);

                // Add image container
                const imageContainer = document.createElement('div');
                imageContainer.className = 'image-container';
                imageContainer.innerHTML = `
                    <img src="/image/${result.image_path}" alt="${result.image_path}" loading="lazy">
                    <div class="image-filename">${result.image_path}</div>
                    <div class="image-overlay">
                        <div class="overlay-row">
                            <button class="overlay-btn watch-btn">Watch</button>
                            <button class="overlay-btn ir-btn">IR</button>
                        </div>
                        <div class="overlay-row">
                            <button class="overlay-btn submit-btn">Submit</button>
                            <button class="overlay-btn qa-btn">Submit QA</button>
                        </div>
                    </div>
                `;
                imageGrid.appendChild(imageContainer);
            });

            if (data.results.length === 0) {
                showToast('Không tìm thấy kết quả nào', 'error');
            } else {
                showToast(`Tìm thấy ${data.results.length} kết quả`);
            }

        } catch (error) {
            showToast('Lỗi khi tìm kiếm: ' + error.message, 'error');
        }
    });

    // Handle text search
    const querySearch = document.getElementById('query-search');
    const querySearchBtn = querySearch.nextElementSibling;
    
    querySearchBtn.addEventListener('click', async () => {
        const query = querySearch.value.trim();
        if (!query) {
            showToast('Please enter a search query', 'error');
            return;
        }
        
        try {
            const formData = new FormData();
            formData.append('query', query);
            
            const response = await fetch('/search_text', {
                method: 'POST',
                body: formData
            });
            
            if (!response.ok) throw new Error('Search failed');
            
            const results = await response.json();
            updateImageGrid(results);
            
        } catch (error) {
            showToast(error.message, 'error');
        }
    });
    
    // Handle ASR search
    const asrSearch = document.getElementById('asr-search');
    const asrSearchBtn = asrSearch.nextElementSibling;

    asrSearchBtn.addEventListener('click', async () => {
        const query = asrSearch.value.trim();
        if (!query) {
            showToast('Vui lòng nhập từ khóa tìm kiếm', 'error');
            return;
        }

        try {
            const formData = new FormData();
            formData.append('query', query);

            const response = await fetch('/search_asr', {
                method: 'POST',
                body: formData
            });

            if (!response.ok) throw new Error('Search failed');

            const data = await response.json();
            
            if (!data.success) {
                showToast(data.message, 'error');
                return;
            }

            // Clear previous results
            const imageGrid = document.querySelector('.image-grid');
            imageGrid.innerHTML = '';

            // Display results
            data.results.forEach(result => {
                // Add text result
                const textDiv = document.createElement('div');
                textDiv.className = 'asr-result';
                textDiv.style.gridColumn = '1 / -1'; // Span all columns
                textDiv.style.padding = '10px';
                textDiv.style.margin = '10px 0';
                textDiv.style.backgroundColor = '#f5f5f5';
                textDiv.style.borderRadius = '5px';
                textDiv.innerHTML = `
                    <div><strong>Video ID:</strong> ${result.video_id}</div>
                    <div><strong>Time:</strong> ${result.pts_start}s - ${result.pts_end}s</div>
                    <div><strong>Text:</strong> ${result.text}</div>
                `;
                imageGrid.appendChild(textDiv);

                // Add images
                result.images.forEach(imagePath => {
                    const container = document.createElement('div');
                    container.className = 'image-container';
                    container.innerHTML = `
                        <img src="/image/${imagePath}" alt="${imagePath}" loading="lazy">
                        <div class="image-filename">${imagePath}</div>
                        <div class="image-overlay">
                            <div class="overlay-row">
                                <button class="overlay-btn watch-btn">Watch</button>
                                <button class="overlay-btn ir-btn">IR</button>
                            </div>
                            <div class="overlay-row">
                                <button class="overlay-btn submit-btn">Submit</button>
                                <button class="overlay-btn qa-btn">Submit QA</button>
                            </div>
                        </div>
                    `;
                    imageGrid.appendChild(container);
                });
            });

            if (data.results.length === 0) {
                showToast('Không tìm thấy kết quả nào', 'error');
            } else {
                showToast(`Tìm thấy ${data.results.length} kết quả`);
            }

        } catch (error) {
            showToast('Lỗi khi tìm kiếm: ' + error.message, 'error');
        }
    });

    // Handle file/image search
    const fileSearch = document.getElementById('file-search');
    const fileSearchBtn = fileSearch.nextElementSibling;
    
    fileSearchBtn.addEventListener('click', async () => {
        const searchValue = fileSearch.value.trim();
        
        if (searchValue) {
            // Nếu có text trong ô search, thực hiện tìm kiếm theo tên file
            try {
                const formattedValue = formatPath(searchValue);
                const response = await fetch(`/search?query=${encodeURIComponent(formattedValue)}`);
                const data = await response.json();
                
                if (data.success) {
                    // Nếu tìm thấy file, hiển thị ảnh đó
                    const results = [{
                        path: data.image,
                        score: 1.0
                    }];
                    updateImageGrid(results);
                    showToast('Đã tìm thấy ảnh');
                } else {
                    // Nếu không tìm thấy, thông báo lỗi
                    showToast(data.message, 'error');
                }
            } catch (error) {
                showToast('Lỗi khi tìm kiếm', 'error');
            }
        } else {
            // Nếu ô search trống, mở dialog chọn file để tìm ảnh tương tự
            const input = document.createElement('input');
            input.type = 'file';
            input.accept = 'image/*';
            
            input.onchange = async (e) => {
                const file = e.target.files[0];
                if (!file) return;
                
                try {
                    const formData = new FormData();
                    formData.append('image', file);
                    
                    const response = await fetch('/search_image', {
                        method: 'POST',
                        body: formData
                    });
                    
                    if (!response.ok) throw new Error('Image search failed');
                    
                    const results = await response.json();
                    updateImageGrid(results);
                    showToast('Tìm thấy ' + results.length + ' ảnh tương tự');
                    
                } catch (error) {
                    showToast(error.message, 'error');
                }
            };
            
            input.click();
        }
    });
    
    // Function to update image grid with search results
    function updateImageGrid(results) {
        const imageGrid = document.querySelector('.image-grid');
        imageGrid.innerHTML = ''; // Clear existing images
        
        results.forEach(result => {
            const container = document.createElement('div');
            container.className = 'image-container';
            
            container.innerHTML = `
                <img src="/image/${result.path}" alt="${result.path}" loading="lazy">
                <div class="image-filename">${result.path}</div>
                <div class="image-overlay">
                    <div class="overlay-row">
                        <button class="overlay-btn watch-btn">Watch</button>
                        <button class="overlay-btn ir-btn">IR</button>
                    </div>
                    <div class="overlay-row">
                        <button class="overlay-btn submit-btn">Submit</button>
                        <button class="overlay-btn qa-btn">Submit QA</button>
                    </div>
                </div>
            `;
            
            imageGrid.appendChild(container);
        });
        
        if (results.length === 0) {
            showToast('No results found', 'error');
        }
    }
    updateGridColumns();

    // Handle QA Submit button clicks
    // QA Popup handling
    const popup = document.getElementById('qa-popup');
    const qaInput = document.getElementById('qa-input');
    const qaMessages = document.querySelector('.qa-messages');
    const qaCloseBtn = document.querySelector('.qa-close-btn');
    let currentImageFilename = '';
    let handleSubmit = null;

    // Close popup function
    const closePopup = () => {
        popup.style.display = 'none';
        if (handleSubmit) {
            qaInput.removeEventListener('keydown', handleSubmit);
            handleSubmit = null;
        }
    };

    document.addEventListener('click', function(e) {
        if (e.target.classList.contains('qa-btn')) {
            const imageContainer = e.target.closest('.image-container');
            currentImageFilename = imageContainer.querySelector('.image-filename').textContent;
            
            // Clear previous messages and input
            qaMessages.innerHTML = `<div class="qa-message">Ảnh: ${currentImageFilename}</div>`;
            qaInput.value = '';
            
            // Show popup
            popup.style.display = 'flex';
            qaInput.focus();
            
            // Remove old event listener if exists
            if (handleSubmit) {
                qaInput.removeEventListener('keydown', handleSubmit);
            }
            
            // Create new event listener
            handleSubmit = function(e) {
                if (e.key === 'Enter') {
                    const value = qaInput.value.trim();
                    if (value && !isNaN(value)) {
                        // Add message to chat
                        qaMessages.innerHTML += `<div class="qa-message">Số đã nhập: ${value}</div>`;
                        
                        // Hide popup after a short delay
                        setTimeout(() => {
                            popup.style.display = 'none';
                            qaInput.removeEventListener('keydown', handleSubmit);
                            handleSubmit = null;
                        }, 500);
                    }
                }
                // Close on Escape
                if (e.key === 'Escape') {
                    popup.style.display = 'none';
                    qaInput.removeEventListener('keydown', handleSubmit);
                    handleSubmit = null;
                }
            };
            
            // Add event listener for input
            qaInput.addEventListener('keydown', handleSubmit);
        }
    });

    // Close popup when clicking outside or on X button
    popup.addEventListener('click', function(e) {
        if (e.target === popup) {
            closePopup();
        }
    });

    // Close button handler
    qaCloseBtn.addEventListener('click', closePopup);

    // Initialize other search buttons (OCR, ASR)
    document.querySelectorAll('.search-btn').forEach(button => {
        const input = button.previousElementSibling;
        const searchType = input.id;
        
        // Skip if this is query-search or file-search as they're handled separately
        if (searchType === 'query-search' || searchType === 'file-search') {
            return;
        }
        
        button.addEventListener('click', function() {
            const searchValue = input.value.trim();
            if (searchValue) {
                showToast(`${searchType.split('-')[0].toUpperCase()} search not implemented yet`, 'info');
            }
        });
    });
});
