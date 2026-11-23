/**
 * Work page: filter project cards by technology or tag with animated transitions.
 */
(function () {
    'use strict';

    var bar = document.querySelector('[data-filter-bar]');
    var grid = document.querySelector('[data-filter-grid]');
    if (!bar || !grid) return;

    var buttons = Array.prototype.slice.call(bar.querySelectorAll('[data-filter]'));
    var cards = Array.prototype.slice.call(grid.querySelectorAll('.project-card'));
    var status = bar.querySelector('[data-filter-status]');
    var empty = document.querySelector('[data-filter-empty]');
    var reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

    function matches(card, value, kind) {
        if (value === 'all') return true;
        var list = (card.getAttribute('data-' + kind) || '').split('|');
        return list.indexOf(value) !== -1;
    }

    function apply(button) {
        var value = button.getAttribute('data-filter');
        var kind = button.getAttribute('data-filter-kind') || 'skills';

        buttons.forEach(function (b) {
            var active = b === button;
            b.classList.toggle('is-active', active);
            b.setAttribute('aria-pressed', String(active));
        });

        // Feature layout only makes sense for the unfiltered view.
        grid.classList.toggle('is-filtered', value !== 'all');

        var shown = 0;
        cards.forEach(function (card) {
            var show = matches(card, value, kind);
            if (show) shown += 1;

            if (show && card.hidden) {
                card.hidden = false;
                card.classList.add('is-visible');
                if (!reduceMotion && card.animate) {
                    card.animate(
                        [{ opacity: 0, transform: 'translateY(12px) scale(0.98)' }, { opacity: 1, transform: 'none' }],
                        { duration: 420, delay: shown * 40, easing: 'cubic-bezier(0.2, 0.7, 0.2, 1)', fill: 'backwards' }
                    );
                }
            } else if (!show) {
                card.hidden = true;
            }
        });

        if (empty) empty.hidden = shown !== 0;
        if (status) {
            status.textContent = value === 'all'
                ? ''
                : shown + (shown === 1 ? ' project' : ' projects') + ' using ' + value;
        }
    }

    buttons.forEach(function (button) {
        button.addEventListener('click', function () { apply(button); });
    });
})();
