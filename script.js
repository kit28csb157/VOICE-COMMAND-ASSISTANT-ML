// Initialize variables
let recognizing = false;
let recognition;

// Initialize Web Speech API
function initSpeechRecognition() {
    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    
    if (!SpeechRecognition) {
        updateStatus('Speech Recognition not supported in this browser', 'error');
        document.getElementById('startBtn').disabled = true;
        return;
    }

    recognition = new SpeechRecognition();
    recognition.continuous = false;
    recognition.interimResults = false;
    recognition.language = 'en-US';

    recognition.onstart = function() {
        recognizing = true;
        updateStartStopButtons();
        updateStatus('🎤 Listening...', 'listening');
    };

    recognition.onresult = function(event) {
        let interimTranscript = '';
        for (let i = event.resultIndex; i < event.results.length; i++) {
            const transcript = event.results[i][0].transcript;
            if (event.results[i].isFinal) {
                processCommand(transcript);
            } else {
                interimTranscript += transcript;
            }
        }
        if (interimTranscript) {
            updateStatus(`Heard: "${interimTranscript}"`, 'listening');
        }
    };

    recognition.onerror = function(event) {
        updateStatus(`Error: ${event.error}`, 'error');
    };

    recognition.onend = function() {
        recognizing = false;
        updateStartStopButtons();
    };
}

// Update button states
function updateStartStopButtons() {
    document.getElementById('startBtn').disabled = recognizing;
    document.getElementById('stopBtn').disabled = !recognizing;
}

// Update status display
function updateStatus(message, type = 'normal') {
    const statusBox = document.getElementById('statusBox');
    const statusText = document.getElementById('statusText');
    
    statusText.textContent = message;
    statusBox.className = 'status-box';
    
    if (type === 'listening') {
        statusBox.classList.add('listening');
    } else if (type === 'error') {
        statusBox.classList.add('error');
    }
}

// Process voice command
async function processCommand(text) {
    updateStatus(`Processing: "${text}"`, 'normal');
    document.getElementById('textInput').value = text;
    
    try {
        const response = await fetch('/api/process', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ text: text })
        });

        const data = await response.json();
        displayResult(data, text);
    } catch (error) {
        updateStatus(`Error processing command: ${error}`, 'error');
        displayError(error);
    }
}

// Display result
function displayResult(data, spokenText) {
    const resultBox = document.getElementById('resultBox');
    const resultText = document.getElementById('resultText');
    
    if (data.success) {
        resultText.innerHTML = `
            <strong>✓ Command Recognized: ${data.command}</strong><br>
            You said: "${spokenText}"<br>
            Result: ${data.message}
        `;
        resultBox.className = 'result-box success';
        updateStatus(`✓ Success: ${data.message}`, 'normal');
    } else {
        resultText.innerHTML = `
            <strong>✗ No Match</strong><br>
            You said: "${spokenText}"<br>
            Message: ${data.message}
        `;
        resultBox.className = 'result-box error';
        updateStatus(`✗ Error: ${data.message}`, 'error');
    }
}

// Display error
function displayError(error) {
    const resultBox = document.getElementById('resultBox');
    const resultText = document.getElementById('resultText');
    
    resultText.innerHTML = `
        <strong>✗ Error</strong><br>
        ${error.toString()}
    `;
    resultBox.className = 'result-box error';
}

// Load available commands
async function loadCommands() {
    try {
        const response = await fetch('/api/commands');
        const commands = await response.json();
        
        const commandsList = document.getElementById('commandsList');
        commandsList.innerHTML = '';
        
        commands.forEach(cmd => {
            const card = document.createElement('div');
            card.className = 'command-card';
            card.innerHTML = `
                <h4>${cmd.name.replace(/_/g, ' ')}</h4>
                <ul>
                    ${cmd.phrases.map(phrase => `<li>${phrase}</li>`).join('')}
                </ul>
            `;
            commandsList.appendChild(card);
        });
    } catch (error) {
        console.error('Error loading commands:', error);
    }
}

// Event listeners
document.addEventListener('DOMContentLoaded', function() {
    initSpeechRecognition();
    loadCommands();

    // Start listening button
    document.getElementById('startBtn').addEventListener('click', function() {
        if (recognition && !recognizing) {
            recognition.start();
        }
    });

    // Stop listening button
    document.getElementById('stopBtn').addEventListener('click', function() {
        if (recognition && recognizing) {
            recognition.stop();
        }
    });

    // Submit text input button
    document.getElementById('submitBtn').addEventListener('click', function() {
        const text = document.getElementById('textInput').value.trim();
        if (text) {
            processCommand(text);
        }
    });

    // Allow Enter key in text input
    document.getElementById('textInput').addEventListener('keypress', function(e) {
        if (e.key === 'Enter') {
            document.getElementById('submitBtn').click();
        }
    });

    updateStartStopButtons();
});
