/**
 * FindMe Frontend - Main JavaScript
 * Handles form submission and API communication
 */

const API_URL = 'http://localhost:8000/generate-emails';

// DOM Elements
const form = document.getElementById('resume-form');
const fileInput = document.getElementById('resume-file');
const dropZone = document.getElementById('drop-zone');
const dropZoneText = document.getElementById('drop-zone-text');
const fileNameDisplay = document.getElementById('file-name');
const submitBtn = document.getElementById('submit-btn');
const btnText = submitBtn.querySelector('.btn-text');
const btnLoading = submitBtn.querySelector('.btn-loading');
const resultsContainer = document.getElementById('results');
const resultsContent = document.getElementById('results-content');
const errorContainer = document.getElementById('error');
const errorMessage = document.getElementById('error-message');

// Update file name display when file is selected
function updateFileDisplay(file) {
    if (file) {
        fileNameDisplay.textContent = file.name;
        fileNameDisplay.style.display = 'block';
        dropZoneText.textContent = file.name;
        dropZone.style.borderColor = '#000000';
        dropZone.style.background = '#f5f5f5';
    } else {
        fileNameDisplay.style.display = 'none';
        dropZoneText.textContent = 'Drag and drop your resume PDF here';
        dropZone.style.borderColor = '#808080';
        dropZone.style.background = '#ffffff';
    }
}

fileInput.addEventListener('change', (e) => {
    updateFileDisplay(e.target.files[0]);
});

// Drag and drop functionality
dropZone.addEventListener('click', () => {
    fileInput.click();
});

dropZone.addEventListener('dragover', (e) => {
    e.preventDefault();
    dropZone.classList.add('drag-over');
});

dropZone.addEventListener('dragleave', () => {
    dropZone.classList.remove('drag-over');
});

dropZone.addEventListener('drop', (e) => {
    e.preventDefault();
    dropZone.classList.remove('drag-over');
    
    const files = e.dataTransfer.files;
    if (files.length > 0) {
        const file = files[0];
        if (file.type === 'application/pdf' || file.name.endsWith('.pdf')) {
            // Create a new FileList-like object
            const dataTransfer = new DataTransfer();
            dataTransfer.items.add(file);
            fileInput.files = dataTransfer.files;
            updateFileDisplay(file);
        } else {
            showError('Please drop a PDF file');
        }
    }
});

// Prevent default drag behaviors on the document
['dragenter', 'dragover', 'dragleave', 'drop'].forEach(eventName => {
    document.addEventListener(eventName, (e) => {
        e.preventDefault();
        e.stopPropagation();
    }, false);
});

// Handle form submission
form.addEventListener('submit', async (e) => {
    e.preventDefault();
    
    // Hide previous results/errors
    resultsContainer.style.display = 'none';
    errorContainer.style.display = 'none';
    
    // Get form data
    const formData = new FormData(form);
    const file = fileInput.files[0];
    
    if (!file) {
        showError('Please select a resume PDF file');
        return;
    }
    
    // Validate file type
    if (!file.name.endsWith('.pdf')) {
        showError('Please upload a PDF file');
        return;
    }
    
    // Add file to form data
    formData.append('resume', file);
    
    // Show loading state
    setLoadingState(true);
    
    try {
        // Make API request with timeout
        const controller = new AbortController();
        const timeoutId = setTimeout(() => controller.abort(), 300000); // 5 minute timeout
        
        const response = await fetch(API_URL, {
            method: 'POST',
            body: formData,
            signal: controller.signal
        });
        
        clearTimeout(timeoutId);
        
        if (!response.ok) {
            const errorData = await response.json().catch(() => ({ detail: response.statusText }));
            throw new Error(errorData.detail || `HTTP error! status: ${response.status}`);
        }
        
        const data = await response.json();
        
        // Display results
        displayResults(data);
        
    } catch (error) {
        console.error('Error:', error);
        if (error.name === 'AbortError') {
            showError('Request timed out. The pipeline is taking longer than expected. Please try again.');
        } else if (error.message.includes('Failed to fetch') || error.message.includes('ERR_CONNECTION')) {
            showError('Cannot connect to the API server. Please make sure the backend is running on http://localhost:8000');
        } else {
            showError(error.message || 'Failed to generate emails. Please try again.');
        }
    } finally {
        setLoadingState(false);
    }
});

function setLoadingState(loading) {
    if (loading) {
        submitBtn.disabled = true;
        btnText.style.display = 'none';
        btnLoading.style.display = 'inline';
    } else {
        submitBtn.disabled = false;
        btnText.style.display = 'inline';
        btnLoading.style.display = 'none';
    }
}

function displayResults(data) {
    if (!data.emails || data.emails.length === 0) {
        showError('No emails were generated. Please try again with different parameters.');
        return;
    }
    
    resultsContent.innerHTML = '';
    
    data.emails.forEach((email, index) => {
        const emailCard = createEmailCard(email, index + 1, data.total_emails);
        resultsContent.appendChild(emailCard);
    });
    
    resultsContainer.style.display = 'block';
    resultsContainer.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
}

function createEmailCard(email, index, total) {
    const card = document.createElement('div');
    card.className = 'email-card';
    
    const contactName = email.contact_name || 'Unknown';
    const emailAddress = email.email_address || 'Not available';
    const subject = email.subject || 'No subject';
    const body = email.email_content || 'No content';
    
    card.innerHTML = `
        <div class="email-header">
            <div>
                <div class="email-contact">${escapeHtml(contactName)}</div>
                <div class="email-address">${escapeHtml(emailAddress)}</div>
            </div>
            <div class="email-count">Email ${index} of ${total}</div>
        </div>
        <div class="email-subject">${escapeHtml(subject)}</div>
        <div class="email-body">${escapeHtml(body)}</div>
    `;
    
    return card;
}

function showError(message) {
    errorMessage.textContent = message;
    errorContainer.style.display = 'block';
    errorContainer.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
}

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

