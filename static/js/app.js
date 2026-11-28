/**
 * Quantum Whisper — Professional Post-Quantum & QKD Messenger
 * Connects Alice & Bob stations, BB84 Quantum Key Reservoir,
 * Single Session Key Management (eavesdrop check & discard),
 * Post-Quantum ML-KEM-768 (NIST FIPS 203), AES-256-GCM,
 * and Classical Wiretap Intelligence Monitor.
 */

// Application State
const state = {
  isEncryptionOn: true,
  currentCipher: 'ML-KEM-768', // 'ML-KEM-768' or 'AES-256-GCM'
  availableBytes: 0,
  availableBits: 0,
  maxCapacityBytes: 256,
  qubitCount: 128,
  sessionKeyActive: false,
  sessionKeyId: null,
  isEveActive: false,
  eveRate: 0.0,
  latestStepDetails: null,
  latestEvents: [],
  showAllQubits: false,
  activeLifecycleStep: 'derive',
  socket: null,
};

// SVG Icon Templates
const ICONS = {
  lock: `<svg class="svg-icon-md" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="11" width="18" height="11" rx="2" ry="2"></rect><path d="M7 11V7a5 5 0 0 1 10 0v4"></path></svg>`,
  unlock: `<svg class="svg-icon-md" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="11" width="18" height="11" rx="2" ry="2"></rect><path d="M7 11V7a5 5 0 0 1 9.9-1"></path></svg>`,
  photon: `<svg class="svg-icon-sm" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="3"></circle><path d="M3 12h3m12 0h3M12 3v3m0 12v3"></path></svg>`,
};

// DOM Elements Cache
const dom = {
  // Alice Panel
  aliceInput: document.getElementById('aliceInput'),
  aliceSendBtn: document.getElementById('aliceSendBtn'),
  aliceMessages: document.getElementById('aliceMessages'),
  aliceKeyBadge: document.getElementById('aliceKeyBadge'),
  aliceKeyText: document.getElementById('aliceKeyText'),
  aliceCipherIndicator: document.getElementById('aliceCipherIndicator'),

  // Bob Panel
  bobInput: document.getElementById('bobInput'),
  bobSendBtn: document.getElementById('bobSendBtn'),
  bobMessages: document.getElementById('bobMessages'),
  bobKeyBadge: document.getElementById('bobKeyBadge'),
  bobKeyText: document.getElementById('bobKeyText'),
  bobCipherIndicator: document.getElementById('bobCipherIndicator'),

  // Security & Encryption Card
  encryptionStatusCard: document.getElementById('encryptionStatusCard'),
  encryptionToggle: document.getElementById('encryptionToggle'),
  lockIcon: document.getElementById('lockIcon'),
  encryptionStatusTitle: document.getElementById('encryptionStatusTitle'),
  encryptionStatusDesc: document.getElementById('encryptionStatusDesc'),
  cipherSelectBox: document.getElementById('cipherSelectBox'),
  cipherMlkemBtn: document.getElementById('cipherMlkemBtn'),
  cipherAesBtn: document.getElementById('cipherAesBtn'),

  // Key Reservoir & BB84
  reservoirBalanceText: document.getElementById('reservoirBalanceText'),
  keyProgressBar: document.getElementById('keyProgressBar'),
  qubitBatchSlider: document.getElementById('qubitBatchSlider'),
  qubitBatchValue: document.getElementById('qubitBatchValue'),
  qubitCountSelect: document.getElementById('qubitCountSelect'),
  btnHarvestKeys: document.getElementById('btnHarvestKeys'),
  qberValueText: document.getElementById('qberValueText'),
  qberBarFill: document.getElementById('qberBarFill'),
  breachAlertBanner: document.getElementById('breachAlertBanner'),

  // Key Establishment Lifecycle
  keyLifecycleCard: document.getElementById('keyLifecycleCard'),
  lifecycleSteps: document.getElementById('lifecycleSteps'),
  stepExplanationText: document.getElementById('stepExplanationText'),
  sampleQberBox: document.getElementById('sampleQberBox'),
  sampleQberText: document.getElementById('sampleQberText'),
  sampleQberFill: document.getElementById('sampleQberFill'),

  // Qubit Log Table
  qubitLogCard: document.getElementById('qubitLogCard'),
  qubitTable: document.getElementById('qubitTable'),
  qubitTableBody: document.getElementById('qubitTableBody'),
  qubitTableFooter: document.getElementById('qubitTableFooter'),
  btnToggleQubitView: document.getElementById('btnToggleQubitView'),

  // Eve Controls
  eveToggle: document.getElementById('eveToggle'),
  eveSlider: document.getElementById('eveSlider'),
  eveSliderText: document.getElementById('eveSliderText'),
  presetButtons: document.querySelectorAll('.preset-btn'),

  // What Eve Sees & Wiretap Terminal
  eveWiretapLog: document.getElementById('eveWiretapLog'),
  wiretapStatus: document.getElementById('wiretapStatus'),
  eveQuantumChannelStatus: document.getElementById('eveQuantumChannelStatus'),
  evePublicChannelDesc: document.getElementById('evePublicChannelDesc'),
  eveBasesSnippet: document.getElementById('eveBasesSnippet'),
  eveEkSnippet: document.getElementById('eveEkSnippet'),
  eveCtSnippet: document.getElementById('eveCtSnippet'),

  // Tools & Modals
  themeToggleBtn: document.getElementById('themeToggleBtn'),
  btnInspectCircuit: document.getElementById('btnInspectCircuit'),
  btnResetAll: document.getElementById('btnResetAll'),
  btnQuickTour: document.getElementById('btnQuickTour'),
  circuitModal: document.getElementById('circuitModal'),
  circuitOutput: document.getElementById('circuitOutput'),
  btnCloseModal: document.getElementById('btnCloseModal'),
  btnCloseModalFooter: document.getElementById('btnCloseModalFooter'),
  btnRefreshCircuit: document.getElementById('btnRefreshCircuit'),
};

// -------------------------------------------------------------
// Material UI Dark Theme Management
// -------------------------------------------------------------
function initTheme() {
  const savedTheme = localStorage.getItem('quantum_whisper_theme');
  const prefersDark = window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches;

  if (savedTheme === 'dark' || (!savedTheme && prefersDark)) {
    applyTheme('dark');
  } else {
    applyTheme('light');
  }

  if (dom.themeToggleBtn) {
    dom.themeToggleBtn.addEventListener('click', toggleTheme);
  }
}

function applyTheme(theme) {
  if (theme === 'dark') {
    document.body.classList.remove('light-theme');
    document.body.classList.add('dark-theme');
    localStorage.setItem('quantum_whisper_theme', 'dark');
    if (dom.themeToggleBtn) {
      dom.themeToggleBtn.setAttribute('title', 'Switch to Light Theme');
    }
  } else {
    document.body.classList.remove('dark-theme');
    document.body.classList.add('light-theme');
    localStorage.setItem('quantum_whisper_theme', 'light');
    if (dom.themeToggleBtn) {
      dom.themeToggleBtn.setAttribute('title', 'Switch to Material Dark Theme');
    }
  }
}

function toggleTheme() {
  const isDark = document.body.classList.contains('dark-theme');
  applyTheme(isDark ? 'light' : 'dark');
}

// -------------------------------------------------------------
// Initialization
// -------------------------------------------------------------
document.addEventListener('DOMContentLoaded', () => {
  console.log('[Quantum Whisper] Initializing Professional Platform...');
  initTheme();
  setupEventListeners();
  initWebSocket();
  fetchInitialStatus();
  updateEncryptionUI();
  updateBatchUI();
  updateEveUI();
});

// -------------------------------------------------------------
// Event Listeners Setup
// -------------------------------------------------------------
function setupEventListeners() {
  // Alice Message Send
  if (dom.aliceSendBtn) {
    dom.aliceSendBtn.addEventListener('click', () => handleSendMessage('Alice'));
  }
  if (dom.aliceInput) {
    dom.aliceInput.addEventListener('keydown', (e) => {
      if (e.key === 'Enter' && !e.shiftKey) {
        e.preventDefault();
        handleSendMessage('Alice');
      }
    });
  }

  // Bob Message Send
  if (dom.bobSendBtn) {
    dom.bobSendBtn.addEventListener('click', () => handleSendMessage('Bob'));
  }
  if (dom.bobInput) {
    dom.bobInput.addEventListener('keydown', (e) => {
      if (e.key === 'Enter' && !e.shiftKey) {
        e.preventDefault();
        handleSendMessage('Bob');
      }
    });
  }

  // Encryption ON / OFF Toggle
  if (dom.encryptionToggle) {
    dom.encryptionToggle.addEventListener('change', (e) => {
      state.isEncryptionOn = e.target.checked;
      updateEncryptionUI();
    });
  }

  // Cipher Buttons (ML-KEM-768 vs AES-256)
  if (dom.cipherMlkemBtn) {
    dom.cipherMlkemBtn.addEventListener('click', () => setCipherMode('ML-KEM-768'));
  }
  if (dom.cipherAesBtn) {
    dom.cipherAesBtn.addEventListener('click', () => setCipherMode('AES-256-GCM'));
  }

  // Batch Slider
  if (dom.qubitBatchSlider) {
    dom.qubitBatchSlider.addEventListener('input', (e) => {
      const val = parseInt(e.target.value, 10);
      state.qubitCount = val;
      updateBatchUI();
    });
  }

  // Lifecycle Step Buttons
  if (dom.lifecycleSteps) {
    dom.lifecycleSteps.addEventListener('click', (e) => {
      const btn = e.target.closest('.step-pill');
      if (!btn) return;
      const step = btn.dataset.step;
      if (step) {
        selectLifecycleStep(step);
      }
    });
  }

  // Qubit Log Table View Toggle
  if (dom.btnToggleQubitView) {
    dom.btnToggleQubitView.addEventListener('click', () => {
      state.showAllQubits = !state.showAllQubits;
      dom.btnToggleQubitView.textContent = state.showAllQubits ? 'Show First 24' : 'Show All';
      renderQubitLogTable(state.latestEvents, state.showAllQubits, state.activeLifecycleStep);
    });
  }

  // Harvest Keys Button
  if (dom.btnHarvestKeys) {
    dom.btnHarvestKeys.addEventListener('click', executeQkdExchange);
  }

  // Eve Interception Toggle & Slider
  if (dom.eveToggle) {
    dom.eveToggle.addEventListener('change', (e) => {
      state.isEveActive = e.target.checked;
      if (dom.eveSlider) dom.eveSlider.disabled = !state.isEveActive;
      if (state.isEveActive && state.eveRate === 0) {
        setEveRate(25);
      } else if (!state.isEveActive) {
        setEveRate(0);
      }
      updateEveUI();
    });
  }

  if (dom.eveSlider) {
    dom.eveSlider.addEventListener('input', (e) => {
      setEveRate(parseInt(e.target.value, 10));
      updateEveUI();
    });
  }

  // Eve Preset Buttons
  dom.presetButtons.forEach((btn) => {
    btn.addEventListener('click', () => {
      const rate = parseInt(btn.dataset.rate, 10);
      if (dom.eveToggle) {
        dom.eveToggle.checked = rate > 0;
        state.isEveActive = rate > 0;
        if (dom.eveSlider) dom.eveSlider.disabled = !state.isEveActive;
      }
      setEveRate(rate);
      updateEveUI();
    });
  });

  // Circuit Inspector Modal
  if (dom.btnInspectCircuit) {
    dom.btnInspectCircuit.addEventListener('click', openCircuitModal);
  }
  if (dom.btnCloseModal) {
    dom.btnCloseModal.addEventListener('click', closeCircuitModal);
  }
  if (dom.btnCloseModalFooter) {
    dom.btnCloseModalFooter.addEventListener('click', closeCircuitModal);
  }
  if (dom.btnRefreshCircuit) {
    dom.btnRefreshCircuit.addEventListener('click', loadCircuitSample);
  }

  // Reset Keys Button
  if (dom.btnResetAll) {
    dom.btnResetAll.addEventListener('click', resetAllKeys);
  }

  // Quick Demo / Tour Button
  if (dom.btnQuickTour) {
    dom.btnQuickTour.addEventListener('click', runQuickTour);
  }
}

// -------------------------------------------------------------
// Options Dynamic Updates (Encryption, Cipher, Batch, Eve & QBER)
// -------------------------------------------------------------
function updateEncryptionUI() {
  const isEnOn = state.isEncryptionOn;

  if (dom.encryptionToggle) dom.encryptionToggle.checked = isEnOn;

  if (dom.encryptionStatusCard) {
    if (isEnOn) {
      dom.encryptionStatusCard.classList.remove('encryption-off');
      if (dom.lockIcon) dom.lockIcon.innerHTML = ICONS.lock;
      if (dom.encryptionStatusTitle) dom.encryptionStatusTitle.textContent = 'Quantum & Post-Quantum Encryption Active';

      // Dynamically display description according to selected cipher mode
      if (dom.encryptionStatusDesc) {
        if (state.currentCipher === 'ML-KEM-768') {
          dom.encryptionStatusDesc.textContent = 'Hybrid defense-in-depth: BB84 QKD + ML-KEM-768 (Lattice KEM)';
        } else {
          dom.encryptionStatusDesc.textContent = 'Quantum-Secured: BB84 QKD + AES-256-GCM (Authenticated Symmetric)';
        }
      }
    } else {
      dom.encryptionStatusCard.classList.add('encryption-off');
      if (dom.lockIcon) dom.lockIcon.innerHTML = ICONS.unlock;
      if (dom.encryptionStatusTitle) dom.encryptionStatusTitle.textContent = 'Encryption Disabled (Plaintext Mode)';
      if (dom.encryptionStatusDesc) dom.encryptionStatusDesc.textContent = 'Cleartext frames transmitted across unshielded classical channel';
    }
  }

  // Cipher selection box visibility
  if (dom.cipherSelectBox) {
    dom.cipherSelectBox.style.opacity = isEnOn ? '1' : '0.4';
    dom.cipherSelectBox.style.pointerEvents = isEnOn ? 'auto' : 'none';
  }

  // Input indicator tags
  const indicatorText = isEnOn ? state.currentCipher : 'PLAINTEXT';
  const isOffClass = !isEnOn;

  if (dom.aliceCipherIndicator) {
    dom.aliceCipherIndicator.textContent = indicatorText;
    dom.aliceCipherIndicator.classList.toggle('plain-warning', isOffClass);
  }
  if (dom.bobCipherIndicator) {
    dom.bobCipherIndicator.textContent = indicatorText;
    dom.bobCipherIndicator.classList.toggle('plain-warning', isOffClass);
  }

  // Update What Eve sees crypto snippets
  if (dom.eveEkSnippet) {
    if (!isEnOn) {
      dom.eveEkSnippet.textContent = '[Plaintext Mode - No PQC Public Key Exchanged]';
    } else if (state.currentCipher === 'ML-KEM-768') {
      dom.eveEkSnippet.textContent = '51d6c5738119a543b963b51064bac9fc05954b23...';
    } else {
      dom.eveEkSnippet.textContent = '[Symmetric Mode - No PQC Public Key Exchanged]';
    }
  }

  if (dom.eveCtSnippet) {
    if (!isEnOn) {
      dom.eveCtSnippet.textContent = '[CLEARTEXT SNIFFED - NO ENCRYPTION APPLIED]';
    } else if (state.currentCipher === 'ML-KEM-768') {
      dom.eveCtSnippet.textContent = '4e08a919124fdf278ddbfb1c55944338ea88aa93...';
    } else {
      dom.eveCtSnippet.textContent = '[AES-256-GCM Authenticated Ciphertext + 128-bit Tag]';
    }
  }

  // Update active lifecycle step text and step pill label (ML-KEM for ML-KEM, AES for AES)
  const isAes = state.currentCipher === 'AES-256-GCM';
  const stepMlkemPill = document.getElementById('stepPillMlkem') || (dom.lifecycleSteps ? dom.lifecycleSteps.querySelector('[data-step="mlkem"]') : null);
  if (stepMlkemPill) {
    stepMlkemPill.textContent = isAes ? 'AES' : 'ML-KEM';
    stepMlkemPill.title = isAes ? 'AES-256-GCM Key Generation' : 'ML-KEM-768 Lattice Key Encapsulation';
  }

  const keyLifecycleSubtitle = document.getElementById('keyLifecycleSubtitle');
  if (keyLifecycleSubtitle) {
    keyLifecycleSubtitle.textContent = isAes
      ? 'BB84 QKD & Authenticated AES-256-GCM Lifecycle'
      : 'BB84 QKD & ML-KEM-768 Protocol Lifecycle';
  }

  selectLifecycleStep(state.activeLifecycleStep);

  logToWiretap(
    isEnOn
      ? `[PROTOCOL] Encryption engaged (${state.currentCipher}). Channel secured against quantum and classical eavesdropping.`
      : `[WARNING] Encryption disengaged. Channel operating in unencrypted plaintext mode.`,
    isEnOn ? 'info' : 'warning'
  );
}

function setCipherMode(cipher) {
  state.currentCipher = cipher;
  if (dom.cipherMlkemBtn) dom.cipherMlkemBtn.classList.toggle('active', cipher === 'ML-KEM-768');
  if (dom.cipherAesBtn) dom.cipherAesBtn.classList.toggle('active', cipher === 'AES-256-GCM');
  updateEncryptionUI();
}

function setEveRate(val) {
  state.eveRate = val / 100.0;
  if (dom.eveSlider) dom.eveSlider.value = val;
  if (dom.eveSliderText) dom.eveSliderText.textContent = `${val}%`;
}

function updateBatchUI() {
  const val = state.qubitCount;
  if (dom.qubitBatchValue) dom.qubitBatchValue.textContent = `${val} Photons`;
  if (dom.qubitTableFooter) {
    dom.qubitTableFooter.textContent = `First ${Math.min(24, val)} of ${val} qubits. Z and X are the two bases.`;
  }
  if (dom.evePublicChannelDesc) {
    dom.evePublicChannelDesc.textContent = `Public channel: she hears all ${val} basis announcements and ~${Math.round(val * 0.25)} revealed sample bits, plus the ML-KEM public key and ciphertext. None of it gives her the key.`;
  }
  selectLifecycleStep(state.activeLifecycleStep);
}

function updateEveUI() {
  const activeRate = (state.isEveActive ? state.eveRate : 0.0);
  const ratePct = Math.round(activeRate * 100);
  const expectedQber = activeRate * 0.25;
  const qberPct = (expectedQber * 100).toFixed(1);
  const isBreach = expectedQber > 0.11;

  if (dom.eveSliderText) dom.eveSliderText.textContent = `${Math.round(state.eveRate * 100)}%`;

  if (dom.wiretapStatus) {
    if (!state.isEveActive || state.eveRate === 0) {
      dom.wiretapStatus.textContent = 'Listening';
      dom.wiretapStatus.className = 'wiretap-tag';
    } else {
      dom.wiretapStatus.textContent = `Intercepting (${ratePct}%)`;
      dom.wiretapStatus.className = 'wiretap-tag breach';
    }
  }

  // Update both QBER section and sample error rate synchronously
  updateQberAndErrorRateUI(expectedQber, isBreach);

  // Update Quantum Channel Status in What Eve Sees
  if (dom.eveQuantumChannelStatus) {
    if (state.isEveActive && state.eveRate > 0) {
      dom.eveQuantumChannelStatus.textContent = `Quantum channel: Eve is intercepting ${ratePct}% of qubits (Expected QBER ~${qberPct}%).`;
    } else {
      dom.eveQuantumChannelStatus.textContent = 'Quantum channel: Eve is not touching the qubits.';
    }
  }

  // Update Public Channel Description in What Eve Sees
  if (dom.evePublicChannelDesc) {
    dom.evePublicChannelDesc.textContent = `Public channel: she hears all ${state.qubitCount} basis announcements and ~${Math.round(state.qubitCount * 0.25)} revealed sample bits, plus the ML-KEM public key and ciphertext. None of it gives her the key.`;
  }

  // Update active step in Key establishment
  selectLifecycleStep(state.activeLifecycleStep);
}

// -------------------------------------------------------------
// Centralized Error Rate & QBER Section Synchronizer
// -------------------------------------------------------------
function updateQberAndErrorRateUI(qber, isBreach = null) {
  const numQber = Number(qber || 0);
  const qberPct = (numQber * 100).toFixed(2);
  const samplePct = (numQber * 100).toFixed(1);
  if (isBreach === null) {
    isBreach = numQber > 0.11;
  }

  // 1. QBER Section in Reservoir Card
  if (dom.qberValueText) {
    dom.qberValueText.textContent = `${qberPct}%`;
    dom.qberValueText.className = `qber-value ${isBreach ? 'breach' : (numQber > 0.05 ? 'warning' : 'safe')}`;
  }
  if (dom.qberBarFill) {
    const barWidth = Math.min(100, (numQber / 0.25) * 100);
    dom.qberBarFill.style.width = `${barWidth}%`;
    dom.qberBarFill.className = `qber-fill ${isBreach ? 'breach' : (numQber > 0.05 ? 'warning' : 'safe')}`;
  }

  // 2. Error Rate in Sample (Lifecycle Card)
  if (dom.sampleQberText) {
    dom.sampleQberText.textContent = `Error rate in the sample: ${samplePct}%. The white line is the 11% limit.${isBreach ? ' (Above 11% Shor-Preskill bound - Key buffer discarded)' : ''}`;
  }
  if (dom.sampleQberFill) {
    const barWidth = Math.min(100, (numQber / 0.25) * 100);
    dom.sampleQberFill.style.width = `${barWidth}%`;
    dom.sampleQberFill.className = `sample-qber-fill ${isBreach ? 'breach' : 'safe'}`;
  }

  // 3. Breach Alert Banner
  if (dom.breachAlertBanner) {
    if (isBreach) {
      dom.breachAlertBanner.classList.remove('hidden');
      const body = dom.breachAlertBanner.querySelector('.alert-body');
      if (body) {
        body.textContent = `Eavesdropping detected on channel during transmission. QBER (${samplePct}%) exceeds 11.0% Shor-Preskill bound. Wavefunction collapsed; key buffer discarded.`;
      }
    } else {
      dom.breachAlertBanner.classList.add('hidden');
    }
  }
}

// -------------------------------------------------------------
// Message Sending & Chat Bubbles
// -------------------------------------------------------------
async function handleSendMessage(sender) {
  const isAlice = sender === 'Alice';
  const inputEl = isAlice ? dom.aliceInput : dom.bobInput;
  const sendBtn = isAlice ? dom.aliceSendBtn : dom.bobSendBtn;

  if (!inputEl) return;
  const text = inputEl.value.trim();
  if (!text) return;

  const cipherToSend = state.isEncryptionOn ? state.currentCipher : 'PLAINTEXT';

  // Check active session key if encryption is ON
  if (state.isEncryptionOn) {
    if (!state.sessionKeyActive) {
      alert(`[SESSION KEY NOT ESTABLISHED]\n\nNo active quantum session key is established.\n\nPlease execute "Transmit BB84 Photons" to establish an active 256-bit session key.`);
      return;
    }
  }

  if (sendBtn) sendBtn.disabled = true;

  try {
    const response = await fetch('/api/message/send', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        sender: sender,
        text: text,
        cipher_mode: cipherToSend,
        eve_intercept_prob: state.isEveActive ? state.eveRate : 0.0,
      }),
    });

    if (!response.ok) {
      const err = await response.json();
      const detail = err.detail || {};

      // If eavesdropping was detected during transmission, session key was discarded!
      if (detail.session_key_discarded || detail.error === 'EAVESDROPPING_DETECTED_KEY_DISCARDED' || detail.error === 'SESSION_KEY_COMPROMISED') {
        state.sessionKeyActive = false;
        state.sessionKeyId = null;

        // Immediately update error rate and QBER section with intercepted metrics
        const interceptedQber = Number(detail.qber ?? (state.isEveActive ? Math.max(0.125, state.eveRate * 0.25) : 0.25));
        updateQberAndErrorRateUI(interceptedQber, true);

        if (dom.aliceKeyText) dom.aliceKeyText.textContent = 'COMPROMISED / DISCARDED';
        if (dom.bobKeyText) dom.bobKeyText.textContent = 'COMPROMISED / DISCARDED';

        logToWiretap(`[SECURITY BREACH] Eavesdropping detected during message transmission! QBER surged to ${(interceptedQber * 100).toFixed(1)}%. Active session key compromised and discarded.`, 'breach');
        return;
      }

      throw new Error(detail.message || detail || 'Message transmission failed.');
    }

    const data = await response.json();
    inputEl.value = '';

    // Active session key verified
    state.sessionKeyActive = data.session_key_active ?? true;
    state.sessionKeyId = data.session_key_id;

    if (data.qber !== undefined) {
      updateQberAndErrorRateUI(data.qber, false);
    }

    updateBalances(data.key_reservoir_remaining_bytes, data.key_reservoir_remaining_bits, state.sessionKeyId);
    renderMessageInBothPanels(data);

  } catch (error) {
    console.error('[Send Error]', error);
    alert(`Transmission Error: ${error.message}`);
  } finally {
    if (sendBtn) sendBtn.disabled = false;
    inputEl.focus();
  }
}

function renderMessageInBothPanels(msg) {
  const isAliceSender = msg.sender === 'Alice';
  const timeStr = new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });

  appendBubble(dom.aliceMessages, {
    sender: msg.sender,
    text: isAliceSender ? msg.plaintext : msg.decrypted_text,
    cipherMode: msg.cipher_mode,
    keyBytesUsed: msg.key_bytes_used,
    ciphertextHex: msg.ciphertext_hex,
    kemBytesCount: msg.kem_bytes_count,
    isOutgoing: isAliceSender,
    time: timeStr,
  });

  appendBubble(dom.bobMessages, {
    sender: msg.sender,
    text: !isAliceSender ? msg.plaintext : msg.decrypted_text,
    cipherMode: msg.cipher_mode,
    keyBytesUsed: msg.key_bytes_used,
    ciphertextHex: msg.ciphertext_hex,
    kemBytesCount: msg.kem_bytes_count,
    isOutgoing: !isAliceSender,
    time: timeStr,
  });

  renderWiretapMessage(msg, timeStr);
}

function appendBubble(container, { sender, text, cipherMode, keyBytesUsed, ciphertextHex, kemBytesCount, isOutgoing, time }) {
  if (!container) return;

  const welcome = container.querySelector('.chat-welcome');
  if (welcome) welcome.remove();

  const bubble = document.createElement('div');
  bubble.className = `message-bubble ${isOutgoing ? 'bubble-out' : 'bubble-in'}`;

  const isPlaintext = cipherMode === 'PLAINTEXT';
  const tagClass = isPlaintext ? 'tag-plaintext' : (cipherMode === 'ML-KEM-768' ? 'tag-mlkem' : 'tag-aes');
  const tagLabel = isPlaintext ? 'PLAINTEXT' : `${cipherMode} (Session Key)`;

  bubble.innerHTML = `
    <div class="bubble-content">
      ${escapeHtml(text)}
      ${!isPlaintext && ciphertextHex ? `
        <div class="bubble-raw-cipher" title="Transmitted ciphertext bytes">
          <code>0x${ciphertextHex.substring(0, 24)}...</code>
          ${kemBytesCount ? `<span style="display:block; margin-top:2px; font-size:0.65rem; color:#6366f1;">[ML-KEM-768: ${kemBytesCount}B Lattice KEM Encapsulation]</span>` : ''}
        </div>
      ` : ''}
    </div>
    <div class="bubble-meta">
      <span class="cipher-tag-small ${tagClass}">${tagLabel}</span>
      <span class="time-label">${time}</span>
    </div>
  `;

  container.appendChild(bubble);
  container.scrollTop = container.scrollHeight;
}

function renderWiretapMessage(msg, timeStr) {
  if (!dom.eveWiretapLog) return;

  const isPlain = msg.cipher_mode === 'PLAINTEXT';
  const isMlkem = msg.cipher_mode === 'ML-KEM-768';
  const line = document.createElement('div');
  line.className = `wiretap-line ${isPlain ? 'plaintext-sniff' : ''}`;

  if (isPlain) {
    line.innerHTML = `[${timeStr}] <strong>[CLEARTEXT SNIFFED]</strong> ${msg.sender} &rarr; ${msg.recipient}: "${escapeHtml(msg.plaintext)}" [Unprotected classical channel]`;
  } else if (isMlkem) {
    line.innerHTML = `[${timeStr}] <strong>[POST-QUANTUM KEM CIPHER]</strong> ${msg.sender} &rarr; ${msg.recipient}: 1088-byte ML-KEM-768 encapsulation | Payload: <code>0x${msg.ciphertext_hex.substring(0, 20)}...</code> | Eve Decrypt: Intractable (Module-LWE hardness, FIPS 203)`;
  } else {
    line.innerHTML = `[${timeStr}] <strong>[QUANTUM-KEYED CIPHER]</strong> ${msg.sender} &rarr; ${msg.recipient}: <code>0x${msg.ciphertext_hex.substring(0, 24)}...</code> | Eve Decrypt: "${escapeHtml(msg.eve_garbled_view)}" (Uncrackable without BB84 key)`;
  }

  dom.eveWiretapLog.appendChild(line);
  dom.eveWiretapLog.scrollTop = dom.eveWiretapLog.scrollHeight;
}

function logToWiretap(message, type = 'info') {
  if (!dom.eveWiretapLog) return;
  const line = document.createElement('div');
  line.className = `wiretap-line ${type === 'warning' ? 'plaintext-sniff' : (type === 'breach' ? 'breach-line' : 'muted')}`;
  line.textContent = `[${new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' })}] ${message}`;
  dom.eveWiretapLog.appendChild(line);
  dom.eveWiretapLog.scrollTop = dom.eveWiretapLog.scrollHeight;
}

// -------------------------------------------------------------
// BB84 Key Harvesting & Detailed Establishment Steps Logging
// -------------------------------------------------------------
function selectLifecycleStep(stepName) {
  state.activeLifecycleStep = stepName;

  if (dom.lifecycleSteps) {
    dom.lifecycleSteps.querySelectorAll('.step-pill').forEach((btn) => {
      btn.classList.toggle('active', btn.dataset.step === stepName);
    });
  }

  if (!dom.stepExplanationText) return;

  const total = state.qubitCount;
  const eveActiveRate = (state.isEveActive ? state.eveRate : 0.0);
  const evePct = Math.round(eveActiveRate * 100);
  const expectedQber = (eveActiveRate * 25.0).toFixed(1);
  const isBreach = eveActiveRate * 0.25 > 0.11;
  const isEnOn = state.isEncryptionOn;
  const cipher = state.currentCipher;
  const keyId = state.sessionKeyId || '59765e419285';

  const stepGenerators = {
    prepare: () => {
      if (state.latestStepDetails?.prepare && state.latestStepDetails.prepare.total_prepared === total) {
        return state.latestStepDetails.prepare.summary;
      }
      return `Alice generates ${total} random classical bits and prepares single photons across conjugate Z (|0⟩, |1⟩) and X (|+⟩, |−⟩) bases. Expected distribution: ~${Math.round(total * 0.5)} Z-basis, ~${Math.round(total * 0.5)} X-basis.`;
    },
    transit: () => {
      return `Photons travel across unshielded quantum optical fiber link. Heisenberg's Uncertainty Principle guarantees eavesdropping disturbs quantum superpositions. Eve probe rate: ${evePct}%. ${eveActiveRate > 0 ? `Eve intercepting ${evePct}% of qubits (Wavefunction disturbance injected; expected QBER ${expectedQber}%).` : `Eve is currently inactive (channel undisturbed).`}`;
    },
    measure: () => {
      if (state.latestStepDetails?.measure && state.latestStepDetails.measure.total_measured === total) {
        return state.latestStepDetails.measure.summary;
      }
      return `Bob independently chooses random measurement bases (Z or X) without knowing Alice's choices: expected ~${Math.round(total * 0.5)} Z-basis, ~${Math.round(total * 0.5)} X-basis. Non-matching bases yield 50% random outcomes.`;
    },
    sift: () => {
      if (state.latestStepDetails?.sift && state.latestStepDetails.sift.total_qubits === total) {
        return state.latestStepDetails.sift.summary;
      }
      return `Alice and Bob publicly compare bases. Matching bases are retained; mismatched bases are dropped. Expected sifted raw key: ~${Math.round(total * 0.5)} bits (50% yield). Mismatched bases dropped: ~${Math.round(total * 0.5)} bits.`;
    },
    check: () => {
      if (state.latestStepDetails?.check && state.latestStepDetails.check.total_qubits === total) {
        return state.latestStepDetails.check.summary;
      }
      return `Alice and Bob publicly compare a random test sample (~${Math.round(total * 0.25)} bits) to estimate QBER against the 11.0% Shor-Preskill limit. Error rate in the sample: ${expectedQber}%. The white line is the 11% limit. ${isBreach ? 'BREACH ALERT: QBER exceeds 11% Shor-Preskill bound! Key exchange will be aborted.' : 'PASS: Error rate below 11% threshold; channel proven secure.'}`;
    },
    mlkem: () => {
      if (!isEnOn) {
        return `Encryption is currently toggled OFF. Encryption layer is disabled in plaintext mode.`;
      }
      if (cipher === 'AES-256-GCM') {
        return `Station 01 and Station 02 establish a 256-bit symmetric session key using Authenticated AES-256-GCM with a 96-bit unique IV and 128-bit GHASH authentication tag to guarantee message integrity.`;
      }
      return `Station 02 generates an ML-KEM-768 keypair based on Module Learning with Errors (MLWE, NIST FIPS 203 Category 3). Station 01 encapsulates a 256-bit post-quantum shared secret, producing a 1088-byte lattice ciphertext. Public key (ek): 1184 bytes.`;
    },
    derive: () => {
      if (!isEnOn) {
        return `Encryption is currently toggled OFF. Cleartext frames are transmitted directly across the unshielded channel without key derivation.`;
      }
      if (isBreach) {
        return `Key exchange aborted: QBER ${expectedQber}% is above the 11% limit: possible eavesdropper. There is nothing to encrypt with.`;
      }
      if (cipher === 'ML-KEM-768') {
        return `HKDF-SHA256 mixes the leftover QKD bits (subtracted by Shannon mutual information leakage 2*h(Q)) and the ML-KEM secret into one AES-256 key, so breaking one method is not enough. Fingerprints: Alice ${keyId}, Bob ${keyId}. They match.`;
      }
      return `HKDF-SHA256 derives a 256-bit authenticated AES-256-GCM session key directly from sifted QKD bits. Fingerprints: Alice ${keyId}, Bob ${keyId}. They match.`;
    },
  };

  const fn = stepGenerators[stepName];
  dom.stepExplanationText.textContent = fn ? fn() : 'Select a step to view details.';

  // Synchronize Qubit log table to correspond directly to the selected step
  renderQubitLogTable(state.latestEvents, state.showAllQubits, stepName);
}

function renderQubitLogTable(events, showAll = false, step = state.activeLifecycleStep || 'derive') {
  if (!dom.qubitTableBody) return;

  // Dynamically highlight relevant columns in the table header for this stage
  const ths = dom.qubitTable ? dom.qubitTable.querySelectorAll('thead th') : [];
  if (ths.length >= 7) {
    ths.forEach(th => th.classList.remove('col-active'));
    if (step === 'prepare') {
      ths[1].classList.add('col-active'); // Alice bit
      ths[2].classList.add('col-active'); // Alice qubit
    } else if (step === 'transit') {
      ths[2].classList.add('col-active'); // Alice qubit
      ths[5].classList.add('col-active'); // Transit/Eve status
    } else if (step === 'measure') {
      ths[3].classList.add('col-active'); // Bob basis
      ths[4].classList.add('col-active'); // Bob read
    } else if (step === 'sift') {
      ths[5].classList.add('col-active'); // Sifting (kept/dropped)
    } else if (step === 'check') {
      ths[6].classList.add('col-active'); // Error check
    } else if (step === 'mlkem') {
      ths[6].classList.add('col-active'); // Post-quantum layer
    } else if (step === 'derive') {
      ths[5].classList.add('col-active');
      ths[6].classList.add('col-active');
    }
  }

  if (!events || events.length === 0) {
    dom.qubitTableBody.innerHTML = `<tr><td colspan="7" class="qubit-empty">Transmit BB84 photons to view quantum state telemetry for the <strong>${step}</strong> stage.</td></tr>`;
    if (dom.qubitTableFooter) dom.qubitTableFooter.textContent = 'No qubit telemetry recorded yet.';
    return;
  }

  const total = events.length;
  const limit = showAll ? total : Math.min(24, total);

  let rows = '';
  for (let i = 0; i < limit; i++) {
    const ev = events[i];
    const idx = (ev.index !== undefined ? ev.index : i) + 1;
    const stateLabel = ev.alice_state || (ev.alice_bit === 0 ? (ev.alice_basis === 'Z' ? '|0>' : '|+>') : (ev.alice_basis === 'Z' ? '|1>' : '|->'));
    const basisClass = ev.alice_basis === 'X' ? 'state-tag-x' : 'state-tag-z';
    const bobRead = (ev.bob_measured !== undefined && ev.bob_measured !== null) ? ev.bob_measured : (ev.bob_measured_bit ?? '-');

    let bobBasisHtml = '—';
    let bobReadHtml = '—';
    let siftingHtml = '—';
    let checkHtml = '—';

    if (step === 'prepare') {
      bobBasisHtml = `<span class="col-dim">—</span>`;
      bobReadHtml = `<span class="col-dim">—</span>`;
      siftingHtml = `<span class="col-dim">—</span>`;
      checkHtml = `<span class="col-dim">—</span>`;
    } else if (step === 'transit') {
      bobBasisHtml = `<span class="col-dim">in flight</span>`;
      bobReadHtml = `<span class="col-dim">in flight</span>`;
      if (ev.eve_intercepted) {
        siftingHtml = `<span class="tag-intercepted" title="Eve intercepted in ${ev.eve_basis || 'Z'} basis">intercepted (${ev.eve_basis || 'Z'})</span>`;
      } else {
        siftingHtml = `<span class="col-dim">undisturbed</span>`;
      }
      checkHtml = `<span class="col-dim">—</span>`;
    } else if (step === 'measure') {
      bobBasisHtml = `<strong>${ev.bob_basis}</strong>`;
      bobReadHtml = `<strong>${bobRead}</strong>`;
      siftingHtml = `<span class="col-dim">—</span>`;
      checkHtml = `<span class="col-dim">—</span>`;
    } else if (step === 'sift') {
      bobBasisHtml = `${ev.bob_basis}`;
      bobReadHtml = `${bobRead}`;
      siftingHtml = ev.bases_match
        ? `<span class="sift-kept">kept (${ev.alice_basis})</span>`
        : `<span class="sift-dropped">dropped</span>`;
      checkHtml = `<span class="col-dim">—</span>`;
    } else if (step === 'check') {
      bobBasisHtml = `${ev.bob_basis}`;
      bobReadHtml = `${bobRead}`;
      siftingHtml = ev.bases_match
        ? `<span class="sift-kept">kept</span>`
        : `<span class="sift-dropped">dropped</span>`;
      if (ev.is_test) {
        checkHtml = ev.bits_match
          ? `<span class="err-checked">checked (match)</span>`
          : `<span class="err-breach">checked (error!)</span>`;
      } else if (ev.bases_match) {
        checkHtml = `<span class="sift-kept">retained for key</span>`;
      } else {
        checkHtml = `<span class="col-dim">—</span>`;
      }
    } else if (step === 'mlkem') {
      bobBasisHtml = `${ev.bob_basis}`;
      bobReadHtml = `${bobRead}`;
      siftingHtml = ev.bases_match
        ? `<span class="sift-kept">kept</span>`
        : `<span class="sift-dropped">dropped</span>`;
      if (ev.bases_match && !ev.is_test) {
        checkHtml = state.currentCipher === 'AES-256-GCM'
          ? `<span class="tag-aes">AES-256 key</span>`
          : `<span class="tag-mlkem-mix">QKD raw key</span>`;
      } else if (ev.is_test) {
        checkHtml = `<span class="col-dim">sample used</span>`;
      } else {
        checkHtml = `<span class="col-dim">—</span>`;
      }
    } else { // 'derive'
      bobBasisHtml = `${ev.bob_basis}`;
      bobReadHtml = `${bobRead}`;
      siftingHtml = ev.bases_match
        ? `<span class="sift-kept">kept</span>`
        : `<span class="sift-dropped">dropped</span>`;
      if (ev.bases_match && !ev.is_test) {
        checkHtml = `<span class="sift-kept">derived key bit</span>`;
      } else if (ev.is_test) {
        checkHtml = `<span class="col-dim">sample purged</span>`;
      } else {
        checkHtml = `<span class="col-dim">—</span>`;
      }
    }

    rows += `
      <tr>
        <td>${idx}</td>
        <td>${ev.alice_bit}</td>
        <td class="${basisClass}">${ev.alice_basis} ${stateLabel}</td>
        <td>${bobBasisHtml}</td>
        <td>${bobReadHtml}</td>
        <td>${siftingHtml}</td>
        <td>${checkHtml}</td>
      </tr>
    `;
  }

  dom.qubitTableBody.innerHTML = rows;

  const isAesMode = state.currentCipher === 'AES-256-GCM';
  const footerDescriptions = {
    prepare: `Prepare stage: Alice prepared ${total} qubits in Z and X bases. Bob has not received or measured them yet.`,
    transit: `Transit stage: Photons in optical channel. ${events.some(e => e.eve_intercepted) ? 'Eavesdropping activity observed on channel.' : 'Channel unperturbed.'}`,
    measure: `Measure stage: Bob measured ${total} qubits in independent bases. Basis sifting not yet performed.`,
    sift: `Sift stage: Alice & Bob compared bases. Matching bases kept (~50% yield); mismatched dropped.`,
    check: `Check stage: 50% sample tested to estimate QBER against the 11% Shor-Preskill bound.`,
    mlkem: isAesMode
      ? `AES stage: 256-bit authenticated AES-256-GCM session key prepared from surviving QKD bits.`
      : `ML-KEM stage: NIST FIPS 203 post-quantum lattice secret encapsulated to combine with QKD bits.`,
    derive: `Derive key stage: Sifted bits amplified with HKDF-SHA256 into final 256-bit symmetric key.`,
  };

  if (dom.qubitTableFooter) {
    dom.qubitTableFooter.textContent = `${footerDescriptions[step] || 'Z and X are the two bases.'} (Showing ${limit} of ${total} qubits)`;
  }
}

function updateWhatEveSees(info) {
  if (!info) return;

  if (dom.eveQuantumChannelStatus) {
    if (info.quantum_channel_touched) {
      dom.eveQuantumChannelStatus.textContent = `Quantum channel: Eve intercepted ${info.eve_intercepted_count} of ${info.total_qubits} qubits (${info.eve_probe_prob_pct}%). Wavefunction disturbed.`;
    } else {
      dom.eveQuantumChannelStatus.textContent = 'Quantum channel: Eve is not touching the qubits.';
    }
  }

  if (dom.evePublicChannelDesc) {
    dom.evePublicChannelDesc.textContent = `Public channel: she hears all ${info.total_qubits} basis announcements and ${info.revealed_sample_bits_count} revealed sample bits, plus the ML-KEM public key and ciphertext. None of it gives her the key.`;
  }

  if (dom.eveBasesSnippet && info.bases_string) {
    dom.eveBasesSnippet.textContent = info.bases_string.substring(0, 32) + '...';
  }

  if (dom.eveEkSnippet && info.ml_kem_ek_preview) {
    dom.eveEkSnippet.textContent = info.ml_kem_ek_preview;
  }

  if (dom.eveCtSnippet && info.ml_kem_ct_preview) {
    dom.eveCtSnippet.textContent = info.ml_kem_ct_preview;
  }
}

async function executeQkdExchange() {
  const btn = dom.btnHarvestKeys;
  const numQubits = dom.qubitBatchSlider
    ? parseInt(dom.qubitBatchSlider.value, 10)
    : (dom.qubitCountSelect ? parseInt(dom.qubitCountSelect.value, 10) : 128);
  const eveProb = state.isEveActive ? state.eveRate : 0.0;

  // Initialize both QBER section and sample error rate to zero on generating a new key
  updateQberAndErrorRateUI(0.0, false);

  if (btn) {
    btn.disabled = true;
    btn.textContent = `Simulating Qiskit BB84 (${numQubits} Photons)...`;
  }

  try {
    const res = await fetch('/api/qkd/exchange', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        num_qubits: numQubits,
        eve_intercept_prob: eveProb,
        privacy_amplification: true,
        stream_events: true,
      }),
    });

    if (!res.ok) {
      throw new Error(`Server returned HTTP ${res.status}`);
    }

    const data = await res.json();
    handleQkdBatchResult(data);

  } catch (err) {
    console.error('[QKD Batch Error]', err);
    alert(`QKD Exchange Failed: ${err.message}`);
  } finally {
    if (btn) {
      btn.disabled = false;
      btn.innerHTML = `${ICONS.photon} Transmit BB84 Photons`;
    }
  }
}

function logAllKeyEstablishmentSteps(data) {
  const qberPct = (data.qber * 100).toFixed(2);
  const isAborted = data.aborted;
  const eveProbPct = Math.round((data.eve_intercept_prob ?? (state.isEveActive ? state.eveRate : 0.0)) * 100);

  logToWiretap(`=== [QKD KEY ESTABLISHMENT: ${data.total_qubits} PHOTONS] ===`, 'info');
  logToWiretap(`[STEP 1/8] ALICE: State preparation in conjugate Z {|0>,|1>} and X {|+>,|->} bases.`, 'info');
  logToWiretap(`[STEP 2/8] CHANNEL: Transmitted across optical fiber link. Eve intercept probe: ${eveProbPct}%.`, eveProbPct > 0 ? 'warning' : 'info');
  logToWiretap(`[STEP 3/8] BOB: Performed independent projective measurements in random bases.`, 'info');
  logToWiretap(`[STEP 4/8] SIFTING: Exchanged basis announcements publicly. Retained ${data.sifted_count} matching-basis bits.`, 'info');
  logToWiretap(`[STEP 5/8] PARAMETER ESTIMATION: Compared test sample (${data.test_sample_count} bits). Observed QBER = ${qberPct}%.`, isAborted ? 'breach' : 'info');
  logToWiretap(`[STEP 6/8] THRESHOLD CHECK: QBER (${qberPct}%) vs Shor-Preskill limit (11.0%) -> ${isAborted ? 'REJECTED (Eavesdropping Detected)' : 'PASSED (Channel Secure)'}.`, isAborted ? 'breach' : 'info');

  if (isAborted) {
    logToWiretap(`[BREACH ALERT] Wavefunction collapsed by third-party measurement! Key buffer purged. Active session key discarded.`, 'breach');
  } else {
    logToWiretap(`[STEP 7/8] PRIVACY AMPLIFICATION: Executed HKDF-SHA256 compression (subtracted Shannon leakage 2*h(Q)).`, 'info');
    const keyId = data.deposit?.session_key_id || state.sessionKeyId || 'ACTIVE';
    logToWiretap(`[STEP 8/8] SESSION KEY ESTABLISHED: 256-bit active session key [ID: 0x${keyId}] locked for conversation.`, 'info');
  }
}

function handleQkdBatchResult(data) {
  // Synchronously update QBER status gauge, sample error rate, and breach alert banner
  updateQberAndErrorRateUI(data.qber, data.aborted);

  // 1. Update Key Establishment Lifecycle Steps
  state.latestStepDetails = data.step_details || null;
  selectLifecycleStep(data.aborted ? 'check' : 'derive');

  // 2. Update Qubit Telemetry Log Table
  state.latestEvents = data.all_events || data.events_sample || [];
  renderQubitLogTable(state.latestEvents, state.showAllQubits, state.activeLifecycleStep);

  // 3. Update What Eve Sees
  if (data.what_eve_sees) {
    updateWhatEveSees(data.what_eve_sees);
  }

  // 4. Log all 8 key establishment steps to the wiretap monitor
  logAllKeyEstablishmentSteps(data);

  // Defensively parse balance numbers to guarantee NO NaN / undefined values
  const balBytes = Number(data.deposit?.current_balance_bytes ?? data.deposit?.balance_bytes_after ?? data.telemetry?.available_key_bytes ?? 0);
  const balBits = Number(data.deposit?.current_balance_bits ?? (balBytes * 8));

  state.sessionKeyActive = data.deposit?.session_key_active ?? !data.aborted;
  state.sessionKeyId = data.deposit?.session_key_id || (state.sessionKeyActive ? 'ACTIVE' : null);

  updateBalances(balBytes, balBits, state.sessionKeyId);
}

// -------------------------------------------------------------
// Key Balances & Telemetry
// -------------------------------------------------------------
function updateBalances(bytes, bits, sessionKeyId) {
  const safeBytes = typeof bytes === 'number' && !isNaN(bytes) ? bytes : 0;
  const safeBits = typeof bits === 'number' && !isNaN(bits) ? bits : safeBytes * 8;

  state.availableBytes = safeBytes;
  state.availableBits = safeBits;

  // Key badge text
  let statusText = '';
  if (state.sessionKeyActive) {
    const idStr = sessionKeyId ? ` [ID: 0x${sessionKeyId}]` : ' [ACTIVE]';
    statusText = `256 BITS SESSION${idStr}`;
  } else if (safeBytes > 0) {
    statusText = `${safeBits} BITS (${safeBytes} B)`;
  } else {
    statusText = 'NO ACTIVE KEY';
  }

  if (dom.reservoirBalanceText) dom.reservoirBalanceText.textContent = `${safeBits} Bits (${safeBytes} B)`;
  if (dom.aliceKeyText) dom.aliceKeyText.textContent = statusText;
  if (dom.bobKeyText) dom.bobKeyText.textContent = statusText;

  if (dom.keyProgressBar) {
    const pct = Math.min(100, (safeBytes / state.maxCapacityBytes) * 100);
    dom.keyProgressBar.style.width = `${pct}%`;
  }
}

async function fetchInitialStatus() {
  try {
    const res = await fetch('/api/qkd/status');
    if (!res.ok) return;
    const data = await res.json();

    const balBytes = Number(data.available_bytes ?? 0);
    const balBits = Number(data.available_bits ?? (balBytes * 8));

    state.sessionKeyActive = data.session_key_active ?? false;
    state.sessionKeyId = data.session_key_id;

    updateBalances(balBytes, balBits, state.sessionKeyId);

    if (data.recent_qber && data.recent_qber.length > 0) {
      const lastQber = data.recent_qber[data.recent_qber.length - 1];
      const qPct = (lastQber.qber * 100).toFixed(2);
      if (dom.qberValueText) dom.qberValueText.textContent = `${qPct}%`;
    }
  } catch (e) {
    console.warn('[Status Fetch Warning]', e);
  }
}

async function resetAllKeys() {
  if (!confirm('Confirm reset of quantum key pools and telemetry?')) return;
  try {
    const res = await fetch('/api/qkd/reset', { method: 'POST' });
    if (!res.ok) throw new Error('Reset failed');
    state.sessionKeyActive = false;
    state.sessionKeyId = null;
    updateBalances(0, 0, null);
    updateQberAndErrorRateUI(0.0, false);
    logToWiretap('[SYSTEM RESET] Quantum key reservoir purged. Active session key cleared.', 'info');
  } catch (err) {
    alert(`Reset error: ${err.message}`);
  }
}

// -------------------------------------------------------------
// Qiskit Circuit Inspector Modal
// -------------------------------------------------------------
function openCircuitModal() {
  if (!dom.circuitModal) return;
  dom.circuitModal.showModal();
  loadCircuitSample();
}

function closeCircuitModal() {
  if (dom.circuitModal) dom.circuitModal.close();
}

async function loadCircuitSample() {
  if (!dom.circuitOutput) return;
  dom.circuitOutput.textContent = 'Simulating and generating Qiskit ASCII circuit...';

  const sampleParams = {
    alice_bit: Math.random() > 0.5 ? 1 : 0,
    alice_basis: Math.random() > 0.5 ? 'Z' : 'X',
    eve_intercepted: state.isEveActive,
    eve_basis: Math.random() > 0.5 ? 'Z' : 'X',
    bob_basis: Math.random() > 0.5 ? 'Z' : 'X',
  };

  try {
    const res = await fetch('/api/qkd/circuit', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(sampleParams),
    });

    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const data = await res.json();
    dom.circuitOutput.textContent = data.circuit_ascii;
  } catch (err) {
    dom.circuitOutput.textContent = `Error loading circuit: ${err.message}`;
  }
}

// -------------------------------------------------------------
// Protocol Verification Demo Tour
// -------------------------------------------------------------
async function runQuickTour() {
  const btn = dom.btnQuickTour;
  if (btn) btn.disabled = true;

  try {
    logToWiretap('=== [PROTOCOL DEMO STEP 1/3] Clean QKD Harvest (Eve = 0%) ===', 'info');
    if (dom.eveToggle) {
      dom.eveToggle.checked = false;
      state.isEveActive = false;
      setEveRate(0);
      updateEveUI();
    }
    if (dom.qubitCountSelect) dom.qubitCountSelect.value = '256';

    await executeQkdExchange();
    await delay(1200);

    logToWiretap('=== [PROTOCOL DEMO STEP 2/3] Alice Transmits ML-KEM-768 Protected Message ===', 'info');
    state.isEncryptionOn = true;
    setCipherMode('ML-KEM-768');
    if (dom.aliceInput) dom.aliceInput.value = 'Quantum Whisper verified: BB84 + ML-KEM-768 session active.';
    await handleSendMessage('Alice');
    await delay(1500);

    logToWiretap('=== [PROTOCOL DEMO STEP 3/3] Eve Intercepts Channel at 100% Rate ===', 'breach');
    if (dom.eveToggle) {
      dom.eveToggle.checked = true;
      state.isEveActive = true;
      setEveRate(100);
      updateEveUI();
    }
    await executeQkdExchange();

    alert('Protocol Demonstration Complete:\n\n1. Harvested clean BB84 keys; established 256-bit active session key.\n2. Alice transmitted a post-quantum ML-KEM-768 hybrid encrypted message to Bob.\n3. Eve attempted a 100% interception attack, causing QBER ~25%, triggering the Shor-Preskill breach alert and discarding compromised key material.');

  } catch (err) {
    console.error('[Demo Tour Error]', err);
  } finally {
    if (btn) btn.disabled = false;
  }
}

// -------------------------------------------------------------
// WebSocket Connection
// -------------------------------------------------------------
function initWebSocket() {
  const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
  const wsUrl = `${protocol}//${window.location.host}/ws`;

  try {
    state.socket = new WebSocket(wsUrl);

    state.socket.onopen = () => {
      console.log('[WebSocket] Connected to Quantum Whisper platform.');
    };

    state.socket.onmessage = (event) => {
      try {
        const payload = JSON.parse(event.data);
        handleSocketMessage(payload);
      } catch (e) {
        console.warn('[WebSocket Parse Error]', e);
      }
    };

    state.socket.onclose = () => {
      console.warn('[WebSocket] Connection closed. Reconnecting in 3 seconds...');
      setTimeout(initWebSocket, 3000);
    };

    state.socket.onerror = (err) => {
      console.error('[WebSocket Error]', err);
    };
  } catch (e) {
    console.error('[WebSocket Init Error]', e);
  }
}

function handleSocketMessage(msg) {
  if (msg.type === 'welcome') {
    if (msg.data) {
      const bBytes = Number(msg.data.available_bytes ?? 0);
      const bBits = Number(msg.data.available_bits ?? (bBytes * 8));
      state.sessionKeyActive = msg.data.session_key_active ?? false;
      state.sessionKeyId = msg.data.session_key_id;
      updateBalances(bBytes, bBits, state.sessionKeyId);
    }
  } else if (msg.type === 'qkd_batch_completed') {
    if (msg.data?.deposit) {
      const bBytes = Number(msg.data.deposit.current_balance_bytes ?? msg.data.deposit.balance_bytes_after ?? 0);
      const bBits = Number(msg.data.deposit.current_balance_bits ?? (bBytes * 8));
      state.sessionKeyActive = msg.data.deposit.session_key_active ?? true;
      state.sessionKeyId = msg.data.deposit.session_key_id;
      updateBalances(bBytes, bBits, state.sessionKeyId);
    }
  } else if (msg.type === 'eavesdropper_breach_alert') {
    const qber = Number(msg.data?.qber ?? 0.25);
    updateQberAndErrorRateUI(qber, true);
    state.sessionKeyActive = false;
    state.sessionKeyId = null;
    if (dom.aliceKeyText) dom.aliceKeyText.textContent = 'COMPROMISED / DISCARDED';
    if (dom.bobKeyText) dom.bobKeyText.textContent = 'COMPROMISED / DISCARDED';
  } else if (msg.type === 'system_reset') {
    state.sessionKeyActive = false;
    state.sessionKeyId = null;
    updateBalances(0, 0, null);
    updateQberAndErrorRateUI(0.0, false);
  }
}

// -------------------------------------------------------------
// Utilities
// -------------------------------------------------------------
function escapeHtml(text) {
  if (!text) return '';
  return text
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#039;');
}

function delay(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}
