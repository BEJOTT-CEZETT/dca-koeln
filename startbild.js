// ============================================
// STARTBILD
// 1. Slideshow mit langsamer Bewegung (Startseite und Unterseiten)
// 2. Unterseiten (Projekte, Büro, Werkliste, Kontakt): Das Startbild liegt
//    über dem Inhalt. Wer am Seitenanfang nach oben scrollt oder wischt,
//    gleitet hinauf; nach unten geht es zurück zum Inhalt derselben Seite.
// Bilderliste: HERO_BILDER in projekte.js (vorher einbinden)
// ============================================
(function () {
    const hero = document.getElementById('hero');
    if (!hero || typeof HERO_BILDER === 'undefined') return;
    const bewegungAus = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    const unterseite = hero.hasAttribute('data-unterseite');

    // ---- 1. SLIDESHOW ----
    const HERO_INTERVALL = 7000; // Standzeit pro Bild (ms)
    const HERO_FADE = 1800;      // Überblendung (ms), siehe auch startbild.css

    // Skalierung und Verschiebung (in % der Bildgröße). Die Verschiebung bleibt
    // kleiner als der Skalierungsüberstand, damit keine Bildkanten sichtbar werden.
    const BEWEGUNGEN = [
        { von: [1.00,  0.0,  0.0], bis: [1.10,  0.0,  0.0] },   // langsam hinein
        { von: [1.10,  0.0,  0.0], bis: [1.00,  0.0,  0.0] },   // langsam heraus
        { von: [1.06, -2.0,  0.0], bis: [1.12,  2.0, -1.0] },   // Schwenk nach rechts
        { von: [1.06,  2.0,  0.0], bis: [1.12, -2.0,  1.0] },   // Schwenk nach links
        { von: [1.12,  1.5,  2.0], bis: [1.04, -1.0, -1.0] },   // heraus mit Drift
        { von: [1.04,  0.0,  1.5], bis: [1.10,  0.0, -2.0] },   // hinein, leicht aufwärts
    ];
    let letzteBewegung = -1;

    function kenBurns(img) {
        if (bewegungAus || !img.animate) return;
        let i;
        do { i = Math.floor(Math.random() * BEWEGUNGEN.length); }
        while (i === letzteBewegung);
        letzteBewegung = i;
        const b = BEWEGUNGEN[i];
        const t = ([sc, x, y]) => `translate(${x}%, ${y}%) scale(${sc})`;
        if (img._kb) img._kb.cancel();
        // läuft über Standzeit plus beide Überblendungen, damit das Bild
        // auch beim Ein- und Ausblenden in Bewegung bleibt
        img._kb = img.animate(
            [{ transform: t(b.von) }, { transform: t(b.bis) }],
            { duration: HERO_INTERVALL + HERO_FADE * 2, easing: 'linear', fill: 'forwards' }
        );
    }

    const slides = [...HERO_BILDER].sort(() => Math.random() - 0.5)
        .map(datei => ({ datei, img: null }));
    let aktuell = -1;   // sichtbares Bild
    let gewuenscht = 0; // zuletzt angefordertes Bild
    let sichtbar = false;
    let timer = null;
    const rund = i => (i + slides.length) % slides.length;

    // Bilder werden erst geladen, wenn sie als Nächstes gebraucht werden
    function laden(i) {
        const s = slides[i];
        if (s.img) return s.img;
        const img = document.createElement('img');
        img.className = 'hero-slide';
        img.alt = 'DCA Architekten';
        img.decoding = 'async';
        if (typeof HERO_AUSSCHNITT !== 'undefined' && HERO_AUSSCHNITT[s.datei]) img.style.objectPosition = HERO_AUSSCHNITT[s.datei];
        img.onload = () => { if (gewuenscht === i && aktuell !== i) einblenden(i); };
        img.src = 'hero/' + s.datei;
        hero.insertBefore(img, hero.querySelector('.hero-nav'));
        s.img = img;
        return img;
    }
    function einblenden(i) {
        if (aktuell >= 0) slides[aktuell].img.classList.remove('aktiv');
        else { // erstes Bild steht sofort, ohne Überblendung
            const erstes = slides[i].img;
            erstes.style.transition = 'none';
            setTimeout(() => { erstes.style.transition = ''; }, 100);
        }
        aktuell = i;
        kenBurns(slides[i].img);
        slides[i].img.classList.add('aktiv');
        if (sichtbar) { laden(rund(i + 1)); takt(); }
        else if (slides[i].img._kb) slides[i].img._kb.pause();
    }
    function zeigeSlide(i) {
        gewuenscht = rund(i);
        if (gewuenscht === aktuell) return;
        const img = laden(gewuenscht);
        if (img.complete && img.naturalWidth) einblenden(gewuenscht);
        else takt(); // noch nicht geladen: onload blendet ein, sonst weiter zum nächsten
    }
    function takt() {
        clearTimeout(timer);
        if (sichtbar) timer = setTimeout(() => zeigeSlide(gewuenscht + 1), HERO_INTERVALL);
    }

    // Slideshow läuft nur, solange das Startbild im Fenster ist
    new IntersectionObserver(e => {
        sichtbar = e[e.length - 1].isIntersecting;
        const kb = aktuell >= 0 && slides[aktuell].img._kb;
        if (sichtbar) {
            if (kb && kb.playState === 'paused') kb.play();
            laden(gewuenscht);
            if (aktuell >= 0) laden(rund(aktuell + 1));
            takt();
        } else {
            clearTimeout(timer);
            if (kb && kb.playState === 'running') kb.pause();
        }
    }).observe(hero);

    // Startseite: erstes Bild sofort. Unterseiten: erst nach dem Seitenaufbau.
    if (!unterseite || document.readyState === 'complete') laden(0);
    else window.addEventListener('load', () => laden(0));

    document.getElementById('heroPrev').addEventListener('click', e => {
        e.stopPropagation();
        zeigeSlide(gewuenscht - 1);
    });
    document.getElementById('heroNext').addEventListener('click', e => {
        e.stopPropagation();
        zeigeSlide(gewuenscht + 1);
    });

    // Scroll-Hinweis ausblenden
    const scrollHint = document.getElementById('scrollHint');
    window.addEventListener('scroll', () => {
        scrollHint.style.opacity = window.scrollY > 80 ? '0' : '1';
    }, { passive: true });

    // Schriftzug: über dem Startbild ohne Grund, über dem Seiteninhalt auf Weiß
    const kopf = document.getElementById('site-header');
    function kopfGrund() {
        kopf.classList.toggle('ueber-startbild', !hero.hidden && hero.getBoundingClientRect().bottom > 1);
    }
    window.addEventListener('scroll', kopfGrund, { passive: true });
    window.addEventListener('resize', kopfGrund);
    kopfGrund();

    if (!unterseite) return;

    // ---- 2. GLEITEN AUF DEN UNTERSEITEN ----
    // Im Ruhezustand ist das Startbild ausgeblendet, die Seite endet oben also
    // ganz normal. Schwung aus einer langen Liste bleibt dort hängen; erst eine
    // neue Bewegung nach oben holt das Startbild herein.
    const DAUER = 1100; // Millisekunden, wie auf der Startseite
    const PAUSE = 180;  // so lange muss das Mausrad ruhen, damit es als neue Bewegung zählt
    const wurzel = document.documentElement;
    const kurve = t => t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2;
    let laeuft = false;
    let letztesRad = -Infinity;

    const offen = () => !hero.hidden;
    const overlayOffen = () => !!document.querySelector('.lightbox.aktiv, .saison-overlay.offen');
    const gezoomt = () => !!window.visualViewport && window.visualViewport.scale > 1.05;

    function gleiten(nach, fertig) {
        laeuft = true;
        const start = window.scrollY, weg = nach - start, t0 = performance.now();
        const dauer = bewegungAus ? 1 : DAUER;
        function schritt(jetzt) {
            const t = Math.max(0, Math.min(1, (jetzt - t0) / dauer));
            window.scrollTo(0, start + weg * kurve(t));
            if (t < 1) { requestAnimationFrame(schritt); return; }
            if (fertig) fertig();
            setTimeout(() => { laeuft = false; }, 250);
        }
        requestAnimationFrame(schritt);
    }
    function oeffnen() {
        if (laeuft || offen()) return;
        hero.hidden = false;
        wurzel.classList.add('startbild-offen');
        window.scrollTo(0, hero.offsetHeight); // Inhalt bleibt optisch stehen
        gleiten(0);
    }
    function einklappen() {
        const y = Math.max(0, window.scrollY - hero.offsetHeight);
        hero.hidden = true;
        wurzel.classList.remove('startbild-offen');
        window.scrollTo(0, y);
    }
    function schliessen() {
        if (laeuft || !offen()) return;
        if (window.scrollY >= hero.offsetHeight) einklappen();
        else gleiten(hero.offsetHeight, einklappen);
    }

    window.addEventListener('wheel', e => {
        if (e.ctrlKey || e.deltaY === 0 || overlayOffen()) return;
        const neu = e.timeStamp - letztesRad > PAUSE;
        letztesRad = e.timeStamp;
        if (laeuft) { if (e.cancelable) e.preventDefault(); return; }
        if (offen()) {
            if (e.cancelable) e.preventDefault();
            if (e.deltaY > 0) schliessen(); else if (window.scrollY > 0) gleiten(0);
        } else if (e.deltaY < 0 && window.scrollY <= 1 && neu) {
            if (e.cancelable) e.preventDefault();
            oeffnen();
        }
    }, { passive: false });

    window.addEventListener('keydown', e => {
        if (e.ctrlKey || e.altKey || e.metaKey || overlayOffen()) return;
        const ab = ['ArrowDown', 'PageDown'].includes(e.key)
            || (e.key === ' ' && !e.shiftKey && !e.target.closest('button'));
        const auf = ['ArrowUp', 'PageUp'].includes(e.key);
        if (!ab && !auf) return;
        if (laeuft) { e.preventDefault(); return; }
        if (offen()) { e.preventDefault(); if (ab) schliessen(); }
        else if (auf && !e.repeat && window.scrollY <= 1) { e.preventDefault(); oeffnen(); }
    });

    // Smartphone und Tablet
    let finger = null;
    window.addEventListener('touchstart', e => {
        finger = e.touches.length === 1 && !overlayOffen() && !gezoomt()
            ? { x: e.touches[0].clientX, y: e.touches[0].clientY, oben: window.scrollY <= 1 }
            : null;
    }, { passive: true });
    window.addEventListener('touchend', e => {
        if (!finger) return;
        const f = finger, p = e.changedTouches[0];
        finger = null;
        const dx = p.clientX - f.x, dy = p.clientY - f.y;
        if (Math.abs(dy) < 45 || Math.abs(dy) < Math.abs(dx) * 1.3) return;
        if (offen()) { if (dy < 0) schliessen(); }
        else if (dy > 0 && f.oben && window.scrollY <= 1) oeffnen();
    }, { passive: true });
    window.addEventListener('touchcancel', () => { finger = null; });

    // Klick auf den Menüpunkt der eigenen Seite: zurück zum Inhalt gleiten
    document.querySelectorAll('#bottom-nav a').forEach(a => {
        if (a.pathname !== location.pathname) return;
        a.addEventListener('click', e => {
            if (!offen() || e.ctrlKey || e.metaKey || e.shiftKey) return;
            e.preventDefault();
            schliessen();
        });
    });
})();
