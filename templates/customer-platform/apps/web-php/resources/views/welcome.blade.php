<!doctype html>
<html lang="en">
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Customer Platform · Local AI</title>
    <style>
        :root { color-scheme: light; font-family: system-ui, sans-serif; background: #f4f6f8; color: #17202a; }
        body { max-width: 760px; margin: 3rem auto; padding: 0 1rem; }
        main { background: white; border: 1px solid #dce2e8; border-radius: 12px; padding: 2rem; }
        label { display: block; margin: 1rem 0 .4rem; font-weight: 650; }
        input, textarea, button { box-sizing: border-box; width: 100%; padding: .75rem; font: inherit; }
        input, textarea { border: 1px solid #aab4bf; border-radius: 6px; }
        textarea { min-height: 8rem; }
        button { margin-top: 1rem; border: 0; border-radius: 6px; background: #1457a6; color: white; cursor: pointer; }
        button:disabled { opacity: .65; cursor: wait; }
        pre { white-space: pre-wrap; overflow-wrap: anywhere; background: #f4f6f8; padding: 1rem; border-radius: 6px; }
        .muted { color: #536273; }
    </style>
</head>
<body>
<main>
    <h1>Customer Platform</h1>
    <p class="muted">Development starter · Answers use your selected Local AI project.</p>
    <form id="question-form">
        <label for="project-id">Local AI project ID</label>
        <input id="project-id" name="project_id" required pattern="[a-f0-9]{32}" maxlength="32" autocomplete="off">
        <label for="question">Question</label>
        <textarea id="question" name="question" required maxlength="20000"></textarea>
        <button id="submit" type="submit">Ask Local AI</button>
    </form>
    <section aria-live="polite">
        <h2>Response</h2>
        <p id="status" class="muted">No request sent yet.</p>
        <pre id="answer"></pre>
        <h3>Sources and evidence status</h3>
        <pre id="sources"></pre>
    </section>
</main>
<script>
    const form = document.querySelector('#question-form');
    const button = document.querySelector('#submit');
    const status = document.querySelector('#status');
    const answer = document.querySelector('#answer');
    const sources = document.querySelector('#sources');

    form.addEventListener('submit', async (event) => {
        event.preventDefault();
        button.disabled = true;
        status.textContent = 'Waiting for Local AI…';
        answer.textContent = '';
        sources.textContent = '';
        try {
            const response = await fetch('/api/v1/ai/answer', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json', 'Accept': 'application/json' },
                body: JSON.stringify({
                    project_id: form.elements.project_id.value.trim(),
                    question: form.elements.question.value.trim(),
                }),
            });
            const result = await response.json();
            if (!response.ok) throw new Error(result.error || 'Request failed (' + response.status + ')');
            status.textContent = 'Evidence status: ' + (result.evidence_status || 'not reported');
            answer.textContent = result.answer || 'No answer returned.';
            sources.textContent = JSON.stringify(result.sources || [], null, 2);
        } catch (error) {
            status.textContent = 'Request error';
            answer.textContent = error.message;
        } finally {
            button.disabled = false;
        }
    });
</script>
</body>
</html>
