/**
 * Public site behaviour.
 * Templates declare behaviour with data-* hooks; this file wires them up.
 * Everything is progressive enhancement — pages work without JavaScript.
 *
 *   [data-nav]            sticky nav: scrolled state, sliding indicator, mobile drawer
 *   [data-flash]          dismissible / auto-dismissing flash messages
 *   [data-reveal]         reveal on scroll (auto-staggered per batch)
 *   [data-count]          count-up number when visible
 *   .meter                animated progress meters
 *   [data-scrollspy]      highlights in-page nav links for the visible section
 *   [data-progress]       reading-progress bar for an article
 *   img[data-fallback]    hides broken images and reveals the sibling placeholder
 */
(function () {
    'use strict';

    var doc = document;
    var body = doc.body;
    var reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    var hasIO = 'IntersectionObserver' in window;

    function $(selector, root) { return (root || doc).querySelector(selector); }
    function $$(selector, root) { return Array.prototype.slice.call((root || doc).querySelectorAll(selector)); }

    /* ------------------------------------------------------------------ Nav */
    function initNav() {
        var nav = $('[data-nav]');
        if (!nav) return;

        // Scrolled state
        var ticking = false;
        function onScroll() {
            nav.classList.toggle('is-scrolled', window.scrollY > 8);
            ticking = false;
        }
        window.addEventListener('scroll', function () {
            if (!ticking) { window.requestAnimationFrame(onScroll); ticking = true; }
        }, { passive: true });
        onScroll();

        // Sliding indicator that follows hover and rests on the current page
        var list = $('[data-nav-links]', nav);
        var indicator = $('[data-nav-indicator]', nav);
        if (list && indicator) {
            var links = $$('a', list);
            var current = $('a[aria-current="page"]', list);

            function moveTo(link) {
                if (!link) { indicator.style.opacity = '0'; return; }
                indicator.style.width = link.offsetWidth + 'px';
                indicator.style.transform = 'translateX(' + link.offsetLeft + 'px)';
                indicator.style.opacity = '1';
            }

            // Place instantly on load, then enable transitions.
            indicator.style.transition = 'none';
            moveTo(current);
            requestAnimationFrame(function () { indicator.style.transition = ''; });

            links.forEach(function (link) {
                link.addEventListener('mouseenter', function () { moveTo(link); });
                link.addEventListener('focus', function () { moveTo(link); });
            });
            list.addEventListener('mouseleave', function () { moveTo(current); });
            window.addEventListener('resize', function () { moveTo(current); });
            if (doc.fonts && doc.fonts.ready) doc.fonts.ready.then(function () { moveTo(current); });
        }

        // Mobile drawer
        var toggle = $('[data-nav-toggle]', nav);
        var drawer = $('[data-nav-drawer]', nav);
        if (!toggle || !drawer) return;

        function setOpen(open) {
            toggle.setAttribute('aria-expanded', String(open));
            toggle.setAttribute('aria-label', open ? 'Close menu' : 'Open menu');
            drawer.hidden = !open;
            drawer.classList.toggle('is-open', open);
            body.classList.toggle('nav-open', open);
        }

        toggle.addEventListener('click', function () {
            setOpen(toggle.getAttribute('aria-expanded') !== 'true');
        });
        drawer.addEventListener('click', function (event) {
            if (event.target.closest('a')) setOpen(false);
        });
        doc.addEventListener('keydown', function (event) {
            if (event.key === 'Escape' && toggle.getAttribute('aria-expanded') === 'true') {
                setOpen(false);
                toggle.focus();
            }
        });
        var desktop = window.matchMedia('(min-width: 961px)');
        var onChange = function (e) { if (e.matches) setOpen(false); };
        if (desktop.addEventListener) desktop.addEventListener('change', onChange);
        else if (desktop.addListener) desktop.addListener(onChange);
    }

    /* ---------------------------------------------------------------- Flash */
    function initFlash() {
        $$('[data-flash]').forEach(function (flash) {
            var timer = null;
            function dismiss() {
                if (flash.classList.contains('is-leaving')) return;
                flash.classList.add('is-leaving');
                window.setTimeout(function () { flash.remove(); }, reduceMotion ? 0 : 260);
            }
            var close = $('[data-flash-close]', flash);
            if (close) close.addEventListener('click', dismiss);

            // Errors persist until dismissed; everything else clears itself.
            if (flash.matches('.flash--error, .flash--danger')) return;
            function start() { timer = window.setTimeout(dismiss, 6000); }
            function stop() { window.clearTimeout(timer); }
            flash.addEventListener('mouseenter', stop);
            flash.addEventListener('mouseleave', start);
            flash.addEventListener('focusin', stop);
            flash.addEventListener('focusout', start);
            start();
        });
    }

    /* ------------------------------------------------------------ Count-up */
    function countUp(el) {
        var raw = el.getAttribute('data-count');
        var target = parseFloat(raw);
        if (isNaN(target) || reduceMotion) return;
        var decimals = (raw.split('.')[1] || '').length;
        var duration = 1100;
        var start = null;
        function frame(ts) {
            if (start === null) start = ts;
            var p = Math.min((ts - start) / duration, 1);
            var eased = 1 - Math.pow(1 - p, 3);
            el.textContent = (target * eased).toFixed(decimals);
            if (p < 1) window.requestAnimationFrame(frame);
            else el.textContent = raw;
        }
        el.textContent = (0).toFixed(decimals);
        window.requestAnimationFrame(frame);
    }

    /* ------------------------------------------- Reveal / count / meters */
    function initReveal() {
        var targets = $$('[data-reveal], [data-count], .meter');
        if (!targets.length) return;

        if (reduceMotion || !hasIO) {
            targets.forEach(function (el) { el.classList.add('is-visible'); });
            return;
        }

        var observer = new IntersectionObserver(function (entries) {
            // Stagger elements that enter the viewport in the same frame.
            var batch = 0;
            entries.forEach(function (entry) {
                if (!entry.isIntersecting) return;
                var el = entry.target;
                observer.unobserve(el);

                if (el.hasAttribute('data-reveal') && !el.style.getPropertyValue('--reveal-delay')) {
                    el.style.setProperty('--reveal-delay', Math.min(batch, 6) * 70 + 'ms');
                    batch += 1;
                }
                el.classList.add('is-visible');
                if (el.hasAttribute('data-count')) countUp(el);
            });
        }, { rootMargin: '0px 0px -6% 0px', threshold: 0.1 });

        targets.forEach(function (el) { observer.observe(el); });
    }

    /* ------------------------------------------------------------ Scrollspy */
    function initScrollspy() {
        var spy = $('[data-scrollspy]');
        if (!spy || !hasIO) return;
        var links = $$('a[href^="#"]', spy);
        var map = {};
        links.forEach(function (link) {
            var section = doc.getElementById(link.getAttribute('href').slice(1));
            if (section) map[section.id] = link;
        });
        var sections = Object.keys(map).map(function (id) { return doc.getElementById(id); });
        if (!sections.length) return;

        var observer = new IntersectionObserver(function (entries) {
            entries.forEach(function (entry) {
                if (!entry.isIntersecting) return;
                links.forEach(function (l) { l.removeAttribute('aria-current'); });
                map[entry.target.id].setAttribute('aria-current', 'true');
            });
        }, { rootMargin: '-35% 0px -60% 0px' });
        sections.forEach(function (s) { observer.observe(s); });
    }

    /* ------------------------------------------------------ Reading progress */
    function initProgress() {
        var bar = $('[data-progress]');
        if (!bar) return;
        var target = doc.getElementById(bar.getAttribute('data-progress')) || body;
        var ticking = false;
        function update() {
            var rect = target.getBoundingClientRect();
            var total = rect.height - window.innerHeight;
            var value = total > 0 ? Math.min(Math.max(-rect.top / total, 0), 1) : 1;
            bar.style.setProperty('--progress', value.toFixed(4));
            ticking = false;
        }
        window.addEventListener('scroll', function () {
            if (!ticking) { window.requestAnimationFrame(update); ticking = true; }
        }, { passive: true });
        window.addEventListener('resize', update);
        update();
    }

    /* -------------------------------------------------------- Image fallback */
    function initImageFallback() {
        doc.addEventListener('error', function (event) {
            var img = event.target;
            if (!(img instanceof HTMLImageElement) || !img.hasAttribute('data-fallback')) return;
            img.hidden = true;
            var placeholder = img.nextElementSibling;
            if (placeholder && placeholder.hasAttribute('data-fallback-target')) placeholder.hidden = false;
        }, true);
    }

    initImageFallback();
    initNav();
    initFlash();
    initReveal();
    initScrollspy();
    initProgress();
})();
