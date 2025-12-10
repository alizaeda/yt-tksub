/**
 * Turkish Video Translator - Frontend Application
 * Handles form submission, job status polling, and UI updates
 */

// State
let currentJobId = null;
let pollingInterval = null;

// DOM Elements
const elements = {
    inputSection: document.getElementById('inputSection'),
    processingSection: document.getElementById('processingSection'),
    resultsSection: document.getElementById('resultsSection'),
    errorSection: document.getElementById('errorSection'),
    
    urlForm: document.getElementById('urlForm'),
    youtubeUrl: document.getElementById('youtubeUrl'),
    targetLanguage: document.getElementById('targetLanguage'),
    translationProvider: document.getElementById('translationProvider'),
    submitBtn: document.getElementById('submitBtn'),
    
    videoTitle: document.getElementById('videoTitle'),
    progressFill: document.getElementById('progressFill'),
    progressStage: document.getElementById('progressStage'),
    progressPercent: document.getElementById('progressPercent'),
    statusMessage: document.getElementById('statusMessage'),
    
    resultVideoTitle: document.getElementById('resultVideoTitle'),
    downloadGrid: document.getElementById('downloadGrid'),
    newVideoBtn: document.getElementById('newVideoBtn'),
    
    errorMessage: document.getElementById('errorMessage'),
    tryAgainBtn: document.getElementById('tryAgainBtn'),
};

// Stage order for timeline highlighting
const stageOrder = [
    'pending',
    'downloading',
    'transcribing',
    'translating',
    'burning_subtitles',
    'completed'
];

// Human-readable stage names
const stageMessages = {
    pending: 'Waiting in queue...',
    downloading: 'Downloading video from YouTube...',
    transcribing: 'Transcribing Turkish audio with AI...',
    translating: 'Translating subtitles to Arabic...',
    burning_subtitles: 'Burning subtitles into video...',
    completed: 'Processing complete!',
    failed: 'Processing failed'
};

/**
 * Show a specific section and hide others
 */
function showSection(sectionName) {
    elements.inputSection.classList.add('hidden');
    elements.processingSection.classList.add('hidden');
    elements.resultsSection.classList.add('hidden');
    elements.errorSection.classList.add('hidden');
    
    switch (sectionName) {
        case 'input':
            elements.inputSection.classList.remove('hidden');
            break;
        case 'processing':
            elements.processingSection.classList.remove('hidden');
            break;
        case 'results':
            elements.resultsSection.classList.remove('hidden');
            break;
        case 'error':
            elements.errorSection.classList.remove('hidden');
            break;
    }
}

/**
 * Update the stage timeline
 */
function updateTimeline(currentStage) {
    const currentIndex = stageOrder.indexOf(currentStage);
    
    stageOrder.forEach((stage, index) => {
        const stageElement = document.getElementById(`stage-${stage}`);
        if (!stageElement) return;
        
        stageElement.classList.remove('active', 'completed');
        
        if (index < currentIndex) {
            stageElement.classList.add('completed');
        } else if (index === currentIndex) {
            stageElement.classList.add('active');
        }
    });
}

/**
 * Update progress display
 */
function updateProgress(progress, videoTitle = null) {
    if (videoTitle) {
        elements.videoTitle.textContent = videoTitle;
    }
    
    const percentage = progress.percentage || 0;
    const stage = progress.stage || 'pending';
    const message = progress.message || stageMessages[stage] || 'Processing...';
    
    elements.progressFill.style.width = `${percentage}%`;
    elements.progressStage.textContent = stageMessages[stage] || stage;
    elements.progressPercent.textContent = `${percentage}%`;
    elements.statusMessage.textContent = message;
    
    updateTimeline(stage);
}

/**
 * Format file size for display
 */
function formatFileSize(bytes) {
    if (!bytes) return '';
    
    const units = ['B', 'KB', 'MB', 'GB'];
    let size = bytes;
    let unitIndex = 0;
    
    while (size >= 1024 && unitIndex < units.length - 1) {
        size /= 1024;
        unitIndex++;
    }
    
    return `${size.toFixed(1)} ${units[unitIndex]}`;
}

/**
 * Display download items
 */
function displayDownloads(files, videoTitle) {
    elements.resultVideoTitle.textContent = videoTitle || 'Your video';
    elements.downloadGrid.innerHTML = '';
    
    files.forEach(file => {
        const item = document.createElement('a');
        item.href = file.url;
        item.className = `download-item ${file.language === 'ar' ? 'arabic' : file.language === 'tr' ? 'turkish' : 'video'}`;
        item.download = file.name;
        
        let icon = '📄';
        let label = file.name;
        
        if (file.type === 'video') {
            icon = '🎬';
            label = 'Video with Arabic Subs';
        } else if (file.language === 'ar') {
            icon = '📝';
            label = 'Arabic Subtitles (SRT)';
        } else if (file.language === 'tr') {
            icon = '📝';
            label = 'Turkish Subtitles (SRT)';
        }
        
        item.innerHTML = `
            <span class="download-icon">${icon}</span>
            <span class="download-label">${label}</span>
            <span class="download-size">${formatFileSize(file.size_bytes)}</span>
        `;
        
        elements.downloadGrid.appendChild(item);
    });
}

/**
 * Submit a new job
 */
async function submitJob(url, targetLanguage, translationProvider) {
    try {
        elements.submitBtn.classList.add('loading');
        elements.submitBtn.disabled = true;
        
        const response = await fetch('/api/jobs', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ 
                url,
                target_language: targetLanguage,
                translation_provider: translationProvider
            }),
        });
        
        if (!response.ok) {
            const error = await response.json();
            throw new Error(error.detail || 'Failed to create job');
        }
        
        const job = await response.json();
        currentJobId = job.id;
        
        showSection('processing');
        updateProgress(job.progress, job.video_title);
        
        // Start polling for status
        startPolling();
        
    } catch (error) {
        console.error('Submit error:', error);
        elements.errorMessage.textContent = error.message;
        showSection('error');
    } finally {
        elements.submitBtn.classList.remove('loading');
        elements.submitBtn.disabled = false;
    }
}

/**
 * Check job status
 */
async function checkJobStatus() {
    if (!currentJobId) return;
    
    try {
        const response = await fetch(`/api/jobs/${currentJobId}`);
        
        if (!response.ok) {
            throw new Error('Failed to get job status');
        }
        
        const job = await response.json();
        
        if (job.status === 'completed') {
            stopPolling();
            await showResults();
        } else if (job.status === 'failed') {
            stopPolling();
            elements.errorMessage.textContent = job.error || 'An error occurred during processing';
            showSection('error');
        } else {
            updateProgress(job.progress, job.video_title);
        }
        
    } catch (error) {
        console.error('Status check error:', error);
        // Don't stop polling on transient errors
    }
}

/**
 * Show results when job is complete
 */
async function showResults() {
    try {
        const response = await fetch(`/api/jobs/${currentJobId}/files`);
        
        if (!response.ok) {
            throw new Error('Failed to get job files');
        }
        
        const result = await response.json();
        
        // Get job details for title
        const jobResponse = await fetch(`/api/jobs/${currentJobId}`);
        const job = await jobResponse.json();
        
        displayDownloads(result.files, job.video_title);
        showSection('results');
        
    } catch (error) {
        console.error('Results error:', error);
        elements.errorMessage.textContent = error.message;
        showSection('error');
    }
}

/**
 * Start polling for job status
 */
function startPolling() {
    stopPolling();
    pollingInterval = setInterval(checkJobStatus, 2000);
}

/**
 * Stop polling
 */
function stopPolling() {
    if (pollingInterval) {
        clearInterval(pollingInterval);
        pollingInterval = null;
    }
}

/**
 * Reset to initial state
 */
function resetApp() {
    stopPolling();
    currentJobId = null;
    elements.youtubeUrl.value = '';
    elements.progressFill.style.width = '0%';
    showSection('input');
}

// Event Listeners
elements.urlForm.addEventListener('submit', (e) => {
    e.preventDefault();
    const url = elements.youtubeUrl.value.trim();
    const targetLanguage = elements.targetLanguage.value;
    const translationProvider = elements.translationProvider.value;
    if (url) {
        submitJob(url, targetLanguage, translationProvider);
    }
});

elements.newVideoBtn.addEventListener('click', resetApp);
elements.tryAgainBtn.addEventListener('click', resetApp);

// Initialize
document.addEventListener('DOMContentLoaded', () => {
    showSection('input');
});
