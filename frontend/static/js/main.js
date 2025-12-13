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
const btnText = document.getElementById('btn-text');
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

// Update button text based on checkbox selection
const linkedinOnlyCheckbox = document.getElementById('use-linkedin-messages-only');
linkedinOnlyCheckbox.addEventListener('change', () => {
    if (linkedinOnlyCheckbox.checked) {
        btnText.textContent = 'Generate LinkedIn Messages';
    } else {
        btnText.textContent = 'Generate Emails';
    }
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
    
    // Get message type selection
    const useLinkedInMessagesOnly = document.getElementById('use-linkedin-messages-only').checked;
    
    // Add file to form data
    formData.append('resume', file);
    
    // Add use_linkedin_messages parameter based on checkbox selection
    formData.append('use_linkedin_messages', useLinkedInMessagesOnly);
    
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
        
        // Debug logging
        console.log('API Response:', data);
        console.log('Emails:', data.emails);
        console.log('LinkedIn Messages:', data.linkedin_messages);
        console.log('Total Emails:', data.total_emails);
        console.log('Total LinkedIn Messages:', data.total_linkedin_messages);
        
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
    console.log('displayResults called with:', data);
    console.log('data.emails:', data.emails, 'type:', typeof data.emails, 'isArray:', Array.isArray(data.emails));
    console.log('data.linkedin_messages:', data.linkedin_messages, 'type:', typeof data.linkedin_messages, 'isArray:', Array.isArray(data.linkedin_messages));
    
    const hasEmails = data.emails && Array.isArray(data.emails) && data.emails.length > 0;
    const hasLinkedInMessages = data.linkedin_messages && Array.isArray(data.linkedin_messages) && data.linkedin_messages.length > 0;
    
    console.log('hasEmails:', hasEmails, 'hasLinkedInMessages:', hasLinkedInMessages);
    
    if (!hasEmails && !hasLinkedInMessages) {
        console.error('No emails or LinkedIn messages found in response');
        showError('No emails or LinkedIn messages were generated. Please try again with different parameters.');
        return;
    }
    
    resultsContent.innerHTML = '';
    
    // Create a map to combine emails and LinkedIn messages by contact name
    const peopleMap = new Map();
    
    // Add emails to map
    if (hasEmails) {
        data.emails.forEach((email) => {
            const key = email.contact_name.toLowerCase();
            if (!peopleMap.has(key)) {
                peopleMap.set(key, {
                    contact_name: email.contact_name,
                    contact_company: email.contact_company || '',
                    job_title: email.job_title || '',
                    job_company: email.job_company || '',
                    email: email,
                    linkedin: null
                });
            } else {
                const person = peopleMap.get(key);
                person.email = email;
            }
        });
    }
    
    // Add LinkedIn messages to map
    if (hasLinkedInMessages) {
        data.linkedin_messages.forEach((msg) => {
            const key = msg.contact_name.toLowerCase();
            if (!peopleMap.has(key)) {
                peopleMap.set(key, {
                    contact_name: msg.contact_name,
                    contact_company: msg.contact_company || '',
                    job_title: msg.job_title || '',
                    job_company: msg.job_company || '',
                    email: null,
                    linkedin: msg
                });
            } else {
                const person = peopleMap.get(key);
                person.linkedin = msg;
            }
        });
    }
    
    // Update heading
    const resultsHeading = document.querySelector('#results h2');
    resultsHeading.textContent = `Generated Contacts (${peopleMap.size})`;
    
    // Display each person with all their information
    let index = 1;
    peopleMap.forEach((person) => {
        const personCard = createPersonCard(person, index, peopleMap.size);
        resultsContent.appendChild(personCard);
        index++;
    });
    
    resultsContainer.style.display = 'block';
    resultsContainer.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
}

function createPersonCard(person, index, total) {
    const card = document.createElement('div');
    card.className = 'person-card';
    
    const name = person.contact_name || 'Unknown';
    const company = person.contact_company || 'Not specified';
    const jobTitle = person.job_title || 'Not specified';
    const jobCompany = person.job_company || 'Not specified';
    
    let emailSection = '';
    if (person.email) {
        const emailAddress = person.email.email_address || 'Not available';
        const emailCandidates = person.email.email_candidates || [];
        const subject = person.email.subject || 'No subject';
        const emailBody = person.email.email_content || 'No content';
        
        let emailCandidatesHtml = '';
        if (emailCandidates.length > 0) {
            emailCandidatesHtml = `
                <div class="info-section">
                    <div class="info-label">Possible Email Addresses:</div>
                    <div class="email-candidates">
                        ${emailCandidates.map(email => `<div class="email-candidate">${escapeHtml(email)}</div>`).join('')}
                    </div>
                </div>
            `;
        }
        
        emailSection = `
            <div class="info-section">
                <div class="info-label">Email Address:</div>
                <div class="info-value email-selected">${escapeHtml(emailAddress)}</div>
            </div>
            ${emailCandidatesHtml}
            <div class="info-section">
                <div class="info-label">Email Subject:</div>
                <div class="email-subject">${escapeHtml(subject)}</div>
            </div>
            <div class="info-section">
                <div class="info-label">Email Message:</div>
                <div class="email-body">${escapeHtml(emailBody)}</div>
            </div>
        `;
    }
    
    let linkedinSection = '';
    if (person.linkedin) {
        const linkedinUrl = person.linkedin.linkedin_url || '';
        const message = person.linkedin.message || 'No message';
        const connectionNote = person.linkedin.connection_request_note || 'No connection note';
        
        linkedinSection = `
            <div class="info-section">
                <div class="info-label">LinkedIn Profile:</div>
                <div class="linkedin-url">
                    <a href="${escapeHtml(linkedinUrl)}" target="_blank" rel="noopener noreferrer">
                        ${escapeHtml(linkedinUrl)}
                    </a>
                </div>
            </div>
            <div class="info-section">
                <div class="info-label">Connection Request Note:</div>
                <div class="email-body">${escapeHtml(connectionNote)}</div>
            </div>
            <div class="info-section">
                <div class="info-label">Full LinkedIn Message:</div>
                <div class="email-body">${escapeHtml(message)}</div>
            </div>
        `;
    } else if (person.email && person.email.linkedin_url) {
        // Show LinkedIn URL if available but no message generated
        linkedinSection = `
            <div class="info-section">
                <div class="info-label">LinkedIn Profile:</div>
                <div class="linkedin-url">
                    <a href="${escapeHtml(person.email.linkedin_url)}" target="_blank" rel="noopener noreferrer">
                        ${escapeHtml(person.email.linkedin_url)}
                    </a>
                </div>
                <div class="info-note">LinkedIn message not generated</div>
            </div>
        `;
    }
    
    card.innerHTML = `
        <div class="person-header">
            <div class="person-number">Person ${index} of ${total}</div>
        </div>
        <div class="person-info-grid">
            <div class="info-section">
                <div class="info-label">Name:</div>
                <div class="info-value">${escapeHtml(name)}</div>
            </div>
            <div class="info-section">
                <div class="info-label">Company:</div>
                <div class="info-value">${escapeHtml(company)}</div>
            </div>
            <div class="info-section">
                <div class="info-label">Job Title:</div>
                <div class="info-value">${escapeHtml(jobTitle)}</div>
            </div>
            <div class="info-section">
                <div class="info-label">Job Company:</div>
                <div class="info-value">${escapeHtml(jobCompany)}</div>
            </div>
        </div>
        ${linkedinSection}
        ${emailSection}
    `;
    
    return card;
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

function createLinkedInCard(msg, index, total) {
    const card = document.createElement('div');
    card.className = 'email-card linkedin-card';
    
    const contactName = msg.contact_name || 'Unknown';
    const linkedinUrl = msg.linkedin_url || '';
    const message = msg.message || 'No message';
    const connectionNote = msg.connection_request_note || 'No connection note';
    
    card.innerHTML = `
        <div class="email-header">
            <div>
                <div class="email-contact">${escapeHtml(contactName)}</div>
                <div class="email-address">
                    <a href="${escapeHtml(linkedinUrl)}" target="_blank" rel="noopener noreferrer">
                        ${escapeHtml(linkedinUrl)}
                    </a>
                </div>
            </div>
            <div class="email-count">LinkedIn Message ${index} of ${total}</div>
        </div>
        <div class="linkedin-section">
            <div class="linkedin-label">Connection Request Note:</div>
            <div class="email-body">${escapeHtml(connectionNote)}</div>
        </div>
        <div class="linkedin-section">
            <div class="linkedin-label">Full Message:</div>
            <div class="email-body">${escapeHtml(message)}</div>
        </div>
    `;
    
    return card;
}

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

