// Simple vanilla JavaScript frontend for the FastAPI RAG backend.
// This file keeps the logic easy to follow for beginners.

const API_URL = 'http://127.0.0.1:8000/query';

const questionInput = document.getElementById('questionInput');
const askButton = document.getElementById('askButton');
const statusText = document.getElementById('statusText');
const errorBox = document.getElementById('errorBox');
const resultSection = document.getElementById('resultSection');
const questionOutput = document.getElementById('questionOutput');
const answerOutput = document.getElementById('answerOutput');
const responseTimeOutput = document.getElementById('responseTimeOutput');
const totalSourcesOutput = document.getElementById('totalSourcesOutput');
const sourcesOutput = document.getElementById('sourcesOutput');

// Show a message in the red error box.
function showError(message) {
  errorBox.textContent = message;
  errorBox.classList.remove('hidden');
}

// Hide the error box when the user tries again.
function clearError() {
  errorBox.textContent = '';
  errorBox.classList.add('hidden');
}

// A tiny markdown-to-text helper for safe beginner-friendly rendering.
// It supports the most common formatting used in answers.
function renderSimpleMarkdown(text) {
  const escaped = text
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;');

  return escaped
    .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
    .replace(/\*(.+?)\*/g, '<em>$1</em>')
    .replace(/\n/g, '<br />');
}

// Render the list of sources as cards.
function renderSources(sources) {
  sourcesOutput.innerHTML = '';

  if (!sources || sources.length === 0) {
    sourcesOutput.innerHTML = '<div class="source-card"><h3>No sources returned</h3><p class="message-text">The backend did not send any matching sources for this answer.</p></div>';
    return;
  }

  sources.forEach((source) => {
    const card = document.createElement('article');
    card.className = 'source-card';

    const badges = `
      <div class="badge-row">
        <span class="badge">${source.category || 'Unknown'}</span>
        <span class="badge">${source.priority || 'Unknown'}</span>
        <span class="badge">${source.status || 'Unknown'}</span>
      </div>
    `;

    card.innerHTML = `
      <h3>${source.ticket_id || 'Unknown Ticket'}</h3>
      <ul class="source-list">
        <li><strong>Subject:</strong> ${source.subject || 'Unknown'}</li>
        <li><strong>Snippet:</strong> ${source.snippet || 'No snippet available.'}</li>
      </ul>
      ${badges}
    `;

    sourcesOutput.appendChild(card);
  });
}

// Fill the answer area with ChatGPT-style stacked messages.
function showConversation(question, answer, responseTime, totalSources, sources) {
  questionOutput.textContent = question;
  answerOutput.innerHTML = renderSimpleMarkdown(answer);
  responseTimeOutput.textContent = `${Number(responseTime || 0).toFixed(1)} sec`;
  totalSourcesOutput.textContent = String(totalSources ?? 0);
  renderSources(sources);
  resultSection.classList.remove('hidden');
  resultSection.scrollIntoView({ behavior: 'smooth', block: 'start' });
}

// Reset the page to a fresh state.
function setLoadingState(isLoading) {
  askButton.disabled = isLoading;
  questionInput.disabled = isLoading;
  statusText.textContent = isLoading ? 'Generating response...' : '';
}

// Ask the backend for an answer.
async function askQuestion() {
  const question = questionInput.value.trim();

  if (!question) {
    showError('Please enter a question before clicking Ask.');
    return;
  }

  clearError();
  setLoadingState(true);

  try {
    const response = await fetch(API_URL, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({ question }),
    });

    if (!response.ok) {
      const errorPayload = await response.json().catch(() => null);
      const errorMessage = errorPayload?.detail || `Backend error: ${response.status}`;
      throw new Error(errorMessage);
    }

    const data = await response.json();

    showConversation(
      data.question || question,
      data.answer || 'No answer returned.',
      data.response_time,
      data.total_sources,
      data.sources || []
    );
  } catch (error) {
    const message = error instanceof Error ? error.message : 'Something went wrong while calling the backend.';
    showError(message);
  } finally {
    setLoadingState(false);
  }
}

// Ask when the button is clicked.
askButton.addEventListener('click', askQuestion);

// Ask when the user presses Enter without Shift.
questionInput.addEventListener('keydown', (event) => {
  if (event.key === 'Enter' && !event.shiftKey) {
    event.preventDefault();
    askQuestion();
  }
});