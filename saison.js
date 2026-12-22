// ============================================
// SAISON-KACHEL (z. B. Weihnachtsgruß)
// Einstellungen stehen in projekte.js unter SAISON_KACHEL.
// Die Kachel steht vor dem ersten Projekt und öffnet beim Klick
// ein Overlay mit dem Video (oder, ohne Video, mit dem Bild).
// Sie ist kein Projekt: keine Werkliste, keine Vor/Zurück-Navigation.
// ============================================
function saisonKachelEinfuegen(grid) {
    if (typeof SAISON_KACHEL === 'undefined' || !SAISON_KACHEL.aktiv) return;
    const k = SAISON_KACHEL;
    if (k.bis && new Date() > new Date(k.bis + 'T23:59:59')) return;

    const mitVideo = !!k.video;
    const bw = mitVideo ? k.videoBreite : k.breite;
    const bh = mitVideo ? k.videoHoehe : k.hoehe;

    const css = document.createElement('style');
    css.textContent = `
        .saison-overlay {
            position: fixed; inset: 0; z-index: 10000;
            background: rgba(28, 30, 33, 0.96);
            display: flex; align-items: center; justify-content: center;
            opacity: 0; visibility: hidden;
            transition: opacity 0.4s ease, visibility 0s linear 0.4s;
            cursor: pointer;
        }
        .saison-overlay.offen {
            opacity: 1; visibility: visible;
            transition: opacity 0.4s ease, visibility 0s;
        }
        .saison-karte {
            display: block;
            height: min(90vh, calc(90vw * ${bh} / ${bw}));
            aspect-ratio: ${bw} / ${bh};
            width: auto;
            background: #2a2e33 center / contain no-repeat;
            object-fit: contain;
            box-shadow: 0 2rem 6rem rgba(0,0,0,0.45);
            cursor: pointer;
        }
        .saison-schliessen {
            position: absolute; top: 1.5rem; right: 2rem;
            background: none; border: 0; padding: 0.5rem;
            color: rgba(255,255,255,0.8);
            font: 300 3.2rem/1 "Segoe UI", -apple-system, sans-serif;
            cursor: pointer;
        }
        .saison-ton {
            position: absolute; bottom: 1.5rem; left: 50%; transform: translateX(-50%);
            background: none; border: 0; padding: 0.5rem 1rem;
            color: rgba(255,255,255,0.7);
            font: 300 1.1rem/1 "Segoe UI", -apple-system, sans-serif;
            letter-spacing: 0.12em; text-transform: uppercase;
            cursor: pointer;
        }
        .saison-schliessen:hover, .saison-ton:hover { color: #fff; }
    `;
    document.head.appendChild(css);

    // Kachel
    const thumb = document.createElement('a');
    thumb.href = '#' + k.anker;
    thumb.className = 'thumb saison-thumb';
    thumb.innerHTML = `
        <img src="${k.vorschau}" alt="${k.alt}" loading="lazy" decoding="async">
        <div class="title">${k.titel}</div>
    `;
    grid.insertBefore(thumb, grid.firstChild);

    // Overlay
    const overlay = document.createElement('div');
    overlay.className = 'saison-overlay';
    overlay.setAttribute('role', 'dialog');
    overlay.setAttribute('aria-modal', 'true');
    overlay.setAttribute('aria-label', k.titel);
    overlay.innerHTML = mitVideo
        ? `<button class="saison-schliessen" aria-label="Schließen">&times;</button>
           <video class="saison-karte" playsinline preload="none"
                  poster="${k.videoPoster || ''}" aria-label="${k.alt}"
                  controlslist="nodownload" disablepictureinpicture></video>
           <button class="saison-ton">Ton aus</button>`
        : `<button class="saison-schliessen" aria-label="Schließen">&times;</button>
           <div class="saison-karte" role="img" aria-label="${k.alt}"></div>`;
    document.body.appendChild(overlay);
    const karte = overlay.querySelector('.saison-karte');
    const ton = overlay.querySelector('.saison-ton');

    function tonText() { if (ton) ton.textContent = karte.muted ? 'Ton an' : 'Ton aus'; }

    function abspielen() {
        const p = karte.play();
        // Falls der Browser Ton blockiert: stumm starten
        if (p && p.catch) p.catch(() => { karte.muted = true; tonText(); karte.play().catch(() => {}); });
    }

    function oeffnen() {
        overlay.classList.add('offen');
        document.documentElement.style.overflow = 'hidden';
        if (mitVideo) {
            if (!karte.getAttribute('src')) karte.src = k.video;
            karte.currentTime = 0;
            tonText();
            abspielen();
        } else {
            karte.style.backgroundImage = `url("${k.bild}")`;
        }
    }
    function schliessen() {
        overlay.classList.remove('offen');
        document.documentElement.style.overflow = '';
        if (mitVideo) karte.pause();
        if (location.hash === '#' + k.anker) {
            history.replaceState(null, '', location.pathname + location.search);
        }
    }

    thumb.addEventListener('click', e => {
        e.preventDefault();
        history.replaceState(null, '', '#' + k.anker);
        oeffnen();
    });
    overlay.addEventListener('click', e => {
        if (e.target === karte) {
            // Klick aufs Video: Pause / weiter / nach dem Ende neu starten
            if (mitVideo) { karte.paused ? abspielen() : karte.pause(); }
            return;
        }
        if (e.target === ton) {
            karte.muted = !karte.muted; tonText();
            return;
        }
        schliessen();
    });
    document.addEventListener('keydown', e => {
        if (e.key === 'Escape' && overlay.classList.contains('offen')) schliessen();
    });
    overlay.addEventListener('contextmenu', e => e.preventDefault());

    // Direktlink, z. B. dca.koeln/#weihnachtsgruss
    // (Browser starten Video mit Ton nur nach einem Klick; dann stumm)
    if (location.hash === '#' + k.anker) oeffnen();
}
