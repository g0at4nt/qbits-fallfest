/**
 * visualizer.js: 60 FPS HTML5 Canvas Quantum Channel & Particle Visualizer.
 * Renders optical photon transmission, non-orthogonal basis states,
 * and Eve's wavefunction collapse perturbations in real time.
 */

class QuantumChannelVisualizer {
  constructor(canvasId) {
    this.canvas = document.getElementById(canvasId);
    if (!this.canvas) {
      console.error(`Canvas element #${canvasId} not found.`);
      return;
    }
    this.ctx = this.canvas.getContext('2d');
    this.photons = [];
    this.sparks = [];
    this.ripples = [];
    this.animationId = null;
    this.isEveActive = false;
    this.eveInterceptRate = 0.0;

    this.initCanvasSize();
    window.addEventListener('resize', () => this.initCanvasSize());
    this.startLoop();
  }

  initCanvasSize() {
    const parent = this.canvas.parentElement;
    const rect = parent ? parent.getBoundingClientRect() : { width: 560 };
    const dpr = window.devicePixelRatio || 1;
    this.width = Math.max(300, (rect.width || 560) - 16);
    this.height = 150;
    this.canvas.width = this.width * dpr;
    this.canvas.height = this.height * dpr;
    this.ctx.scale(dpr, dpr);
  }

  setEveState(isActive, interceptRate) {
    this.isEveActive = isActive;
    this.eveInterceptRate = interceptRate;
  }

  /**
   * Launch a sequence of photons based on simulated QKD batch events.
   */
  launchBatch(events, onComplete) {
    if (!events || events.length === 0) return;

    const sample = events.slice(0, 32);
    sample.forEach((ev, idx) => {
      setTimeout(() => {
        this.spawnPhoton(ev);
        if (idx === sample.length - 1 && onComplete) {
          setTimeout(onComplete, 1200);
        }
      }, idx * 65);
    });
  }

  spawnPhoton(eventData) {
    const isZBasis = eventData.alice_basis === 'Z';
    const color = isZBasis ? '#00f0ff' : '#c084fc';

    this.photons.push({
      x: 35,
      y: this.height / 2,
      baseY: this.height / 2,
      speed: 4.8 + Math.random() * 0.8,
      radius: 5,
      basis: eventData.alice_basis,
      bit: eventData.alice_bit,
      label: eventData.alice_state || (isZBasis ? (eventData.alice_bit ? '|1⟩' : '|0⟩') : (eventData.alice_bit ? '|-⟩' : '|+⟩')),
      color: color,
      eveIntercepted: eventData.eve_intercepted,
      eveBasis: eventData.eve_basis,
      bobBasis: eventData.bob_basis,
      basesMatch: eventData.bases_match,
      bitsMatch: eventData.bits_match,
      hasCollapsed: false,
      trail: [],
      alpha: 1.0,
      phase: Math.random() * Math.PI * 2,
    });
  }

  createSparks(x, y, color = '#ef4444') {
    for (let i = 0; i < 14; i++) {
      const angle = Math.random() * Math.PI * 2;
      const speed = 1.5 + Math.random() * 3.5;
      this.sparks.push({
        x: x,
        y: y,
        vx: Math.cos(angle) * speed,
        vy: Math.sin(angle) * speed,
        color: color,
        life: 1.0,
        decay: 0.03 + Math.random() * 0.04,
        size: 2 + Math.random() * 2,
      });
    }
  }

  createRipple(x, y, color = 'rgba(239, 68, 68, 0.8)') {
    this.ripples.push({
      x: x,
      y: y,
      radius: 6,
      maxRadius: 38,
      color: color,
      alpha: 0.9,
    });
  }

  startLoop() {
    const loop = () => {
      this.update();
      this.render();
      this.animationId = requestAnimationFrame(loop);
    };
    this.animationId = requestAnimationFrame(loop);
  }

  update() {
    const eveX = this.width / 2;
    const bobX = this.width - 35;

    // Update photons
    for (let i = this.photons.length - 1; i >= 0; i--) {
      const p = this.photons[i];
      p.x += p.speed;
      p.phase += 0.18;
      // Wave oscillation: Z basis vertical, X basis diagonal frequency
      const freq = p.basis === 'Z' ? 8 : 12;
      p.y = p.baseY + Math.sin(p.phase) * freq;

      // Add to trail
      p.trail.push({ x: p.x, y: p.y, alpha: 0.6 });
      if (p.trail.length > 10) p.trail.shift();

      // Check Eve interception point
      if (!p.hasCollapsed && p.x >= eveX - 10 && p.x <= eveX + 10) {
        if (p.eveIntercepted) {
          p.hasCollapsed = true;
          this.createSparks(eveX, p.y, '#ef4444');
          this.createRipple(eveX, p.y, 'rgba(239, 68, 68, 0.7)');
          p.color = '#ef4444'; // Red shift indicating collapse
        }
      }

      // Check Bob detection point
      if (p.x >= bobX) {
        if (p.basesMatch && p.bitsMatch) {
          this.createSparks(bobX, p.y, '#10b981');
        } else {
          this.createSparks(bobX, p.y, '#64748b');
        }
        this.photons.splice(i, 1);
      }
    }

    // Update sparks
    for (let i = this.sparks.length - 1; i >= 0; i--) {
      const s = this.sparks[i];
      s.x += s.vx;
      s.y += s.vy;
      s.life -= s.decay;
      if (s.life <= 0) {
        this.sparks.splice(i, 1);
      }
    }

    // Update ripples
    for (let i = this.ripples.length - 1; i >= 0; i--) {
      const r = this.ripples[i];
      r.radius += 1.8;
      r.alpha -= 0.04;
      if (r.alpha <= 0 || r.radius >= r.maxRadius) {
        this.ripples.splice(i, 1);
      }
    }
  }

  render() {
    const { ctx, width, height } = this;
    ctx.clearRect(0, 0, width, height);

    const centerY = height / 2;
    const eveX = width / 2;
    const aliceX = 35;
    const bobX = width - 35;

    // 1. Draw Optical Channel Guide / Fiber Beam
    const beamGrad = ctx.createLinearGradient(aliceX, centerY, bobX, centerY);
    beamGrad.addColorStop(0, 'rgba(56, 189, 248, 0.25)');
    beamGrad.addColorStop(0.5, this.isEveActive ? 'rgba(239, 68, 68, 0.3)' : 'rgba(0, 240, 255, 0.25)');
    beamGrad.addColorStop(1, 'rgba(168, 85, 247, 0.25)');

    ctx.strokeStyle = beamGrad;
    ctx.lineWidth = 3;
    ctx.beginPath();
    ctx.moveTo(aliceX, centerY);
    ctx.lineTo(bobX, centerY);
    ctx.stroke();

    // Dotted wave boundary guidelines
    ctx.strokeStyle = 'rgba(255, 255, 255, 0.04)';
    ctx.lineWidth = 1;
    ctx.setLineDash([4, 6]);
    ctx.beginPath();
    ctx.moveTo(aliceX, centerY - 20);
    ctx.lineTo(bobX, centerY - 20);
    ctx.moveTo(aliceX, centerY + 20);
    ctx.lineTo(bobX, centerY + 20);
    ctx.stroke();
    ctx.setLineDash([]);

    // 2. Draw Alice Transmitter Station Node (Left)
    ctx.fillStyle = '#0284c7';
    ctx.beginPath();
    ctx.arc(aliceX, centerY, 12, 0, Math.PI * 2);
    ctx.fill();
    ctx.strokeStyle = '#38bdf8';
    ctx.lineWidth = 2;
    ctx.stroke();

    ctx.fillStyle = '#f8fafc';
    ctx.font = 'bold 9px "Fira Code", monospace';
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.fillText('TX', aliceX, centerY);

    // 3. Draw Bob Receiver Station Node (Right)
    ctx.fillStyle = '#7e22ce';
    ctx.beginPath();
    ctx.arc(bobX, centerY, 12, 0, Math.PI * 2);
    ctx.fill();
    ctx.strokeStyle = '#a855f7';
    ctx.lineWidth = 2;
    ctx.stroke();

    ctx.fillStyle = '#f8fafc';
    ctx.fillText('RX', bobX, centerY);

    // 4. Draw Eve Interception Tap Node (Center)
    ctx.beginPath();
    ctx.arc(eveX, centerY, 15, 0, Math.PI * 2);
    if (this.isEveActive) {
      ctx.fillStyle = 'rgba(239, 68, 68, 0.25)';
      ctx.fill();
      ctx.strokeStyle = '#ef4444';
      ctx.lineWidth = 2;
      ctx.stroke();
      ctx.fillStyle = '#ef4444';
      ctx.fillText('EVE', eveX, centerY);
    } else {
      ctx.fillStyle = 'rgba(255, 255, 255, 0.03)';
      ctx.fill();
      ctx.strokeStyle = 'rgba(255, 255, 255, 0.12)';
      ctx.lineWidth = 1;
      ctx.stroke();
      ctx.fillStyle = '#64748b';
      ctx.fillText('TAP', eveX, centerY);
    }

    // 5. Render Ripples
    for (const r of this.ripples) {
      ctx.save();
      ctx.strokeStyle = r.color;
      ctx.globalAlpha = Math.max(0, r.alpha);
      ctx.lineWidth = 2;
      ctx.beginPath();
      ctx.arc(r.x, r.y, r.radius, 0, Math.PI * 2);
      ctx.stroke();
      ctx.restore();
    }

    // 6. Render Photons and Trails
    for (const p of this.photons) {
      // Trail
      for (let j = 0; j < p.trail.length; j++) {
        const pt = p.trail[j];
        const ratio = (j + 1) / p.trail.length;
        ctx.fillStyle = p.color;
        ctx.globalAlpha = ratio * 0.4;
        ctx.beginPath();
        ctx.arc(pt.x, pt.y, p.radius * ratio * 0.7, 0, Math.PI * 2);
        ctx.fill();
      }

      // Main photon body
      ctx.save();
      ctx.globalAlpha = 1.0;
      ctx.shadowColor = p.color;
      ctx.shadowBlur = 12;
      ctx.fillStyle = p.color;
      ctx.beginPath();
      ctx.arc(p.x, p.y, p.radius, 0, Math.PI * 2);
      ctx.fill();
      ctx.restore();

      // State label above photon
      ctx.fillStyle = '#ffffff';
      ctx.font = '8px "Fira Code", monospace';
      ctx.fillText(p.label, p.x, p.y - 12);
    }

    // 7. Render Sparks
    for (const s of this.sparks) {
      ctx.fillStyle = s.color;
      ctx.globalAlpha = Math.max(0, s.life);
      ctx.beginPath();
      ctx.arc(s.x, s.y, s.size, 0, Math.PI * 2);
      ctx.fill();
    }

    ctx.globalAlpha = 1.0;
  }
}
