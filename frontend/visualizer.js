/**
 * visualizer.js
 *
 * Responsibilities:
 *   1. Fetch /api/transactions and populate the button bar
 *   2. On transaction select: fetch /api/execute, store full steps[] trace
 *   3. nextStep() / reset() / autoExecute() navigate the stored trace
 *   4. render(step) writes into DOM zones — zero business logic
 *
 * DOM zones:
 *   #phaseLabel        – current phase banner
 *   #currentInstruction – op_name + op_description
 *   #hexPanel          – hex_data + hex_label
 *   #scriptDisplay     – all ops, coloured by state
 *   #executionLog      – log_message entries
 *   #stack             – stack_after items
 *   #verificationResult – pass / fail after last step
 *   #txInfo            – transaction metadata
 */

const API_BASE = '';

// ── state ──────────────────────────────────────────────────────────────────────
let currentTxId    = null;
let steps          = [];
let phases         = [];
let currentStep    = -1;   // -1 = before execution begins
let isAutoExecuting = false;
let autoTimer      = null;

// ── boot ───────────────────────────────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', async () => {
    await loadTransactionMenu();
});

async function loadTransactionMenu() {
    const selector = document.getElementById('txSelector');
    try {
        const resp = await fetch(`${API_BASE}/api/transactions`);
        if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
        const data = await resp.json();
        selector.innerHTML = data.transactions
            .map(tx => `<button class="tx-button" onclick="selectTransaction('${tx.id}')">${tx.label}</button>`)
            .join('');
        // Auto-select the first transaction
        if (data.transactions.length > 0) {
            await selectTransaction(data.transactions[0].id);
        }
    } catch (err) {
        selector.innerHTML = `<div style="color:red">⚠️ Cannot connect to backend (${err.message}). Start the Flask server: <code>python backend/api.py</code></div>`;
    }
}

// ── transaction selection ──────────────────────────────────────────────────────
async function selectTransaction(txId) {
    if (isAutoExecuting) {
        clearInterval(autoTimer);
        isAutoExecuting = false;
    }

    // Highlight active button
    document.querySelectorAll('.tx-button').forEach(btn => btn.classList.remove('active'));
    const buttons = document.querySelectorAll('.tx-button');
    // Find the button that calls selectTransaction with this id
    buttons.forEach(btn => {
        if (btn.getAttribute('onclick') === `selectTransaction('${txId}')`) {
            btn.classList.add('active');
        }
    });

    // Show loading state
    document.getElementById('currentInstruction').textContent = 'Loading…';
    document.getElementById('txInfo').innerHTML = '<div class="loading">Fetching transaction data…</div>';
    resetUI();

    try {
        const resp = await fetch(`${API_BASE}/api/execute`, {
            method:  'POST',
            headers: { 'Content-Type': 'application/json' },
            body:    JSON.stringify({ tx_id: txId }),
        });
        if (!resp.ok) {
            const err = await resp.json();
            throw new Error(err.detail || `HTTP ${resp.status}`);
        }
        const data = await resp.json();

        currentTxId = txId;
        steps       = data.steps;
        phases      = data.phases;
        currentStep = -1;

        renderTxInfo(data);
        renderScriptDisplay();   // all steps pending
        document.getElementById('currentInstruction').textContent =
            'Click "Next" to start the script verification process';
        document.getElementById('nextBtn').disabled  = false;
        document.getElementById('autoBtn').disabled  = false;

    } catch (err) {
        document.getElementById('currentInstruction').textContent =
            `⚠️ Error: ${err.message}`;
    }
}

// ── navigation ─────────────────────────────────────────────────────────────────
function nextStep() {
    if (currentStep >= steps.length - 1) return;
    currentStep++;
    render(steps[currentStep]);
    if (currentStep >= steps.length - 1) {
        document.getElementById('nextBtn').disabled = true;
        showVerificationResult(steps[steps.length - 1].result);
    }
}

function reset() {
    if (isAutoExecuting) {
        clearInterval(autoTimer);
        isAutoExecuting = false;
    }
    currentStep = -1;
    resetUI();
    renderScriptDisplay();
    document.getElementById('currentInstruction').textContent =
        'Click "Next" to start the script verification process';
    document.getElementById('nextBtn').disabled = false;
    document.getElementById('autoBtn').disabled = false;
}

function autoExecute() {
    if (isAutoExecuting || currentStep >= steps.length - 1) return;
    isAutoExecuting = true;
    document.getElementById('autoBtn').disabled = true;
    autoTimer = setInterval(() => {
        if (currentStep >= steps.length - 1) {
            clearInterval(autoTimer);
            isAutoExecuting = false;
            return;
        }
        nextStep();
    }, 1500);
}

// ── render ─────────────────────────────────────────────────────────────────────
function render(step) {
    renderPhaseLabel(step);
    renderCurrentInstruction(step);
    renderHexPanel(step);
    renderScriptDisplay();
    renderStack(step.stack_after);
    appendLogEntry(step);
}

function renderPhaseLabel(step) {
    const el = document.getElementById('phaseLabel');
    if (phases.length > 1 && step.phase_label) {
        el.textContent = step.phase_label;
        el.classList.add('visible');
    } else {
        el.classList.remove('visible');
    }
}

function renderCurrentInstruction(step) {
    document.getElementById('currentInstruction').textContent =
        `${step.op_name}  —  ${step.op_description}`;
}

function renderHexPanel(step) {
    const panel = document.getElementById('hexPanel');
    const label = document.getElementById('hexPanelLabel');
    const data  = document.getElementById('hexPanelData');
    if (step.hex_data) {
        label.textContent = step.hex_label || 'Hex data';
        data.textContent  = step.hex_data;
        panel.classList.add('visible');
    } else {
        panel.classList.remove('visible');
    }
}

function renderScriptDisplay() {
    const html = steps.map((s, i) => {
        let cls = 'script-part pending';
        if (i < currentStep)  cls = 'script-part executed';
        if (i === currentStep) cls = 'script-part current';
        if (s.is_synthetic)    cls += ' synthetic';
        return `<span class="${cls}" title="${s.op_description}">${s.op_name}</span>`;
    }).join(' ');
    document.getElementById('scriptDisplay').innerHTML = html || '<span style="color:#888">No script loaded</span>';
}

function renderStack(stackItems) {
    const el = document.getElementById('stack');
    if (!stackItems || stackItems.length === 0) {
        el.innerHTML = '<div class="stack-empty">Stack is empty…</div>';
        return;
    }
    // Top of stack is last item in array; display top-first
    el.innerHTML = [...stackItems].reverse().map(item => `
        <div class="stack-item">
            <div class="item-label">${escHtml(item.label)}</div>
            <div class="item-hex">${escHtml(item.hex)}</div>
            <div class="item-bytes">${item.bytes} byte${item.bytes !== 1 ? 's' : ''}</div>
        </div>
    `).join('');
}

function appendLogEntry(step) {
    const log   = document.getElementById('executionLog');
    const entry = document.createElement('div');
    entry.className = `log-entry ${step.log_level || 'info'}`;
    entry.textContent = `Step ${step.step_index + 1}: ${step.log_message}`;
    log.appendChild(entry);
    log.scrollTop = log.scrollHeight;
}

function showVerificationResult(result) {
    const el = document.getElementById('verificationResult');
    if (result === 'pass') {
        el.innerHTML = '<div class="verification-result verification-success">✅ Transaction verification successful</div>';
    } else if (result === 'fail') {
        el.innerHTML = '<div class="verification-result verification-fail">❌ Transaction verification failed</div>';
    }
}

function renderTxInfo(data) {
    const mempoolUrl = `https://mempool.space/testnet4/tx/${data.txid}`;
    document.getElementById('txInfo').innerHTML = `
        <h3>${data.tx_label}</h3>
        <div class="background-info">
            <h4>📖 Transaction background</h4>
            <p>${escHtml(data.background.description)}</p>
            <p><strong>Technical features:</strong> ${escHtml(data.background.features)}</p>
        </div>
        <p><strong>Transaction ID:</strong>
            <a href="${mempoolUrl}" target="_blank" class="mempool-link">${escHtml(data.txid)}</a>
        </p>
        <p><strong>Description:</strong> ${escHtml(data.description)}</p>
        <p><strong>Network:</strong> Bitcoin ${escHtml(data.network)}</p>
        <p><strong>Steps:</strong> ${data.steps.length} &nbsp;|&nbsp; <strong>Phases:</strong> ${data.phases.length}</p>
    `;
}

// ── helpers ────────────────────────────────────────────────────────────────────
function resetUI() {
    document.getElementById('stack').innerHTML =
        '<div class="stack-empty">Stack is empty, waiting for execution…</div>';
    document.getElementById('executionLog').innerHTML    = '';
    document.getElementById('verificationResult').innerHTML = '';
    document.getElementById('hexPanel').classList.remove('visible');
    document.getElementById('phaseLabel').classList.remove('visible');
}

function escHtml(str) {
    return String(str)
        .replace(/&/g, '&amp;')
        .replace(/</g, '&lt;')
        .replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;');
}

// Expose to onclick handlers in HTML
window.selectTransaction = selectTransaction;
window.nextStep          = nextStep;
window.reset             = reset;
window.autoExecute       = autoExecute;
