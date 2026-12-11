/**
 * Vishal Kolate – Unified Motion & Interaction Engine
 * Lightweight IntersectionObserver, word-reveal splitter, stagger orchestrator,
 * requestAnimationFrame counters, and page loader controller.
 */
(function (window, document) {
    'use strict';

    const DEFAULT_REVEAL_SELECTORS = [
        '.reveal-up',
        '.reveal-left',
        '.reveal-right',
        '.reveal-scale',
        '.reveal-fade',
        '.smooth-fade',
        '.reveal-mask',
        '.image-reveal',
        '.stagger-item',
        '.text-reveal',
    ];

    function isReducedMotion() {
        return window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    }

    function applyStagger(containerSelector, itemSelector, stepMs, maxMs, baseMs) {
        if (isReducedMotion()) return;
        const step = typeof stepMs === 'number' ? stepMs : 55;
        const max = typeof maxMs === 'number' ? maxMs : 320;
        const base = typeof baseMs === 'number' ? baseMs : 0;

        document.querySelectorAll(containerSelector).forEach((container) => {
            container.querySelectorAll(itemSelector).forEach((item, index) => {
                const delay = Math.min(base + index * step, max);
                item.style.setProperty('--vk-stagger-delay', `${delay}ms`);
                item.style.transitionDelay = `${delay}ms`;
            });
        });
    }

    function prepareTextReveals(selector) {
        const nodes = document.querySelectorAll(selector || '.text-reveal[data-text-split="words"]');
        if (!nodes.length || isReducedMotion()) {
            nodes.forEach((el) => el.classList.add('is-visible'));
            return;
        }

        nodes.forEach((el) => {
            if (el.dataset.splitDone === 'true') return;
            const rawText = (el.textContent || '').trim();
            if (!rawText) return;

            el.setAttribute('aria-label', rawText);
            const highlightWord = (el.dataset.textHighlight || '').trim();
            const step = parseInt(el.dataset.wordDelay || '45', 10);
            const words = rawText.split(/\s+/);

            const fragment = document.createDocumentFragment();
            words.forEach((word, index) => {
                const clip = document.createElement('span');
                clip.className = 'text-reveal__clip';
                clip.setAttribute('aria-hidden', 'true');

                const span = document.createElement('span');
                span.className = 'text-reveal__word';
                if (highlightWord && word.toLowerCase().includes(highlightWord.toLowerCase())) {
                    span.classList.add('text-reveal__word--accent');
                }
                span.style.setProperty('--vk-word-delay', `${Math.min(index * step, 380)}ms`);
                span.textContent = word;

                clip.appendChild(span);
                fragment.appendChild(clip);
                if (index < words.length - 1) {
                    fragment.appendChild(document.createTextNode(' '));
                }
            });

            el.textContent = '';
            el.appendChild(fragment);
            el.dataset.splitDone = 'true';
        });
    }

    function initPageLoader(loaderSelector) {
        const loader = document.querySelector(loaderSelector || '#vkPageLoader');
        if (!loader) return;

        const finishLoader = () => {
            loader.classList.add('is-done');
            window.setTimeout(() => {
                if (loader.parentNode) loader.remove();
            }, 650);
        };

        if (document.readyState === 'complete') {
            window.requestAnimationFrame(finishLoader);
        } else {
            window.addEventListener('load', finishLoader, { once: true });
            window.setTimeout(finishLoader, 1600);
        }
    }

    function initObserver(customSelectors, onVisibleCallback) {
        const selectors = Array.isArray(customSelectors) && customSelectors.length
            ? customSelectors.join(', ')
            : DEFAULT_REVEAL_SELECTORS.join(', ');

        const targets = document.querySelectorAll(selectors);
        if (!targets.length) return { revealAll: function () {}, revealInContainer: function () {} };

        function revealElement(el) {
            if (!el.classList.contains('is-visible')) {
                el.classList.add('is-visible');
                if (typeof onVisibleCallback === 'function') {
                    onVisibleCallback(el);
                }
            }
        }

        function revealVisibleInViewport() {
            const thresholdY = window.innerHeight + 60;
            targets.forEach((el) => {
                if (el.getBoundingClientRect().top <= thresholdY) {
                    revealElement(el);
                }
            });
        }

        if (isReducedMotion() || !('IntersectionObserver' in window)) {
            targets.forEach(revealElement);
        } else {
            const observer = new IntersectionObserver(
                (entries, obs) => {
                    entries.forEach((entry) => {
                        if (entry.isIntersecting) {
                            revealElement(entry.target);
                            obs.unobserve(entry.target);
                        }
                    });
                },
                { threshold: 0.02, rootMargin: '0px 0px 60px 0px' }
            );
            targets.forEach((el) => observer.observe(el));
            window.addEventListener('scroll', revealVisibleInViewport, { passive: true });
            revealVisibleInViewport();
        }

        return {
            selectorString: selectors,
            revealAll() {
                targets.forEach(revealElement);
            },
            revealInContainer(container) {
                if (!container) return;
                container.querySelectorAll(selectors).forEach(revealElement);
            },
        };
    }

    function animateCounter(el, durationMs) {
        if (!el) return;
        const target = parseInt(el.getAttribute('data-count'), 10);
        if (Number.isNaN(target) || isReducedMotion() || target === 0) {
            return;
        }
        const duration = typeof durationMs === 'number' ? durationMs : 650;
        const start = window.performance.now();

        function step(now) {
            const progress = Math.min(1, (now - start) / duration);
            const eased = 1 - Math.pow(1 - progress, 3);
            el.textContent = String(Math.round(target * eased));
            if (progress < 1) {
                window.requestAnimationFrame(step);
            } else {
                el.textContent = String(target);
            }
        }

        window.requestAnimationFrame(step);
    }

    function typewriterCycle(el, roles, options) {
        if (!el || !Array.isArray(roles) || !roles.length) return function () {};
        if (isReducedMotion()) {
            el.textContent = roles[0];
            return function () {};
        }

        const cfg = options || {};
        const typeMs = cfg.typeMs || 52;
        const eraseMs = cfg.eraseMs || 28;
        const holdMs = cfg.holdMs || 1800;
        const gapMs = cfg.gapMs || 320;

        let roleIdx = 0;
        let charIdx = roles[0].length;
        let erasing = false;
        let timerId = null;
        let stopped = false;

        el.textContent = roles[0];

        function schedule(delay, fn) {
            if (stopped) return;
            timerId = window.setTimeout(fn, delay);
        }

        function tick() {
            if (stopped) return;
            const current = roles[roleIdx];
            if (!erasing) {
                if (charIdx < current.length) {
                    charIdx += 1;
                    el.textContent = current.slice(0, charIdx);
                    schedule(typeMs, tick);
                } else {
                    erasing = true;
                    schedule(holdMs, tick);
                }
            } else {
                if (charIdx > 0) {
                    charIdx -= 1;
                    el.textContent = current.slice(0, charIdx);
                    schedule(eraseMs, tick);
                } else {
                    erasing = false;
                    roleIdx = (roleIdx + 1) % roles.length;
                    schedule(gapMs, tick);
                }
            }
        }

        schedule(holdMs, () => {
            erasing = true;
            tick();
        });

        return function stop() {
            stopped = true;
            if (timerId) window.clearTimeout(timerId);
        };
    }

    window.VKMotion = {
        DEFAULT_REVEAL_SELECTORS,
        isReducedMotion,
        applyStagger,
        prepareTextReveals,
        initPageLoader,
        initObserver,
        animateCounter,
        typewriterCycle,
    };
})(window, document);
