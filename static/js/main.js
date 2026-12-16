// Vishal Kolate – Art-Directed Portfolio Interactive Scripts

(function () {
    const DEFAULT_PORTRAIT_URL = '/static/images/default-profile.svg';

    function applyProfileImageFallback(img) {
        if (!img || !img.matches || !img.matches('img[data-fallback-default="1"]')) return;
        if (img.dataset.fallbackApplied === '1') return;
        img.dataset.fallbackApplied = '1';
        img.classList.add('hero-frame-img--default');
        if (img.dataset.fallbackAlt) {
            img.alt = img.dataset.fallbackAlt;
        }
        img.src = DEFAULT_PORTRAIT_URL;
    }

    document.addEventListener(
        'error',
        (event) => {
            applyProfileImageFallback(event.target);
        },
        true
    );

    document.querySelectorAll('img[data-fallback-default="1"]').forEach((img) => {
        if (img.complete && img.naturalWidth === 0) {
            applyProfileImageFallback(img);
        }
    });
})();

$(function () {
    const prefersReducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    const $navbar = $('#portfolioNavbar');
    const $desktopNavLinks = $('#portfolioNavbar .nav-link');
    const $drawerNavLinks = $('#mobileNavDrawer .nav-link');
    const $allSectionNavLinks = $('#portfolioNavbar .nav-link, #mobileNavDrawer .nav-link');
    const $scrollProgressBar = $('#scrollProgressBar');
    const $floatingTopBtn = $('#floatingBackToTop');

    const mobileDrawer = document.getElementById('mobileNavDrawer');
    const mobileBackdrop = document.getElementById('mobileDrawerBackdrop');
    const mobileOpenBtn = document.getElementById('mobileMenuOpenBtn');
    const mobileCloseBtn = document.getElementById('mobileMenuCloseBtn');
    const desktopNavList = document.getElementById('vkDesktopNavList');
    const navIndicator = document.getElementById('vkNavIndicator');

    // 1. Mobile Navigation Drawer (Accessible Open/Close + Focus Trap + Escape)
    function isDrawerOpen() {
        return mobileDrawer && mobileDrawer.classList.contains('is-open');
    }

    function getDrawerFocusableElements() {
        if (!mobileDrawer) return [];
        return Array.from(
            mobileDrawer.querySelectorAll('a[href], button:not([disabled]), [tabindex]:not([tabindex="-1"])')
        ).filter((el) => el.offsetParent !== null);
    }

    function openMobileDrawer() {
        if (!mobileDrawer) return;
        mobileDrawer.classList.add('is-open');
        mobileDrawer.setAttribute('aria-hidden', 'false');
        if (mobileBackdrop) mobileBackdrop.classList.add('is-open');
        if (mobileOpenBtn) mobileOpenBtn.setAttribute('aria-expanded', 'true');
        document.body.style.overflow = 'hidden';
        if (mobileCloseBtn) {
            setTimeout(() => mobileCloseBtn.focus(), 60);
        }
    }

    function closeMobileDrawer(restoreFocus = false) {
        if (!mobileDrawer) return;
        mobileDrawer.classList.remove('is-open');
        mobileDrawer.setAttribute('aria-hidden', 'true');
        if (mobileBackdrop) mobileBackdrop.classList.remove('is-open');
        if (mobileOpenBtn) mobileOpenBtn.setAttribute('aria-expanded', 'false');
        document.body.style.overflow = '';
        if (restoreFocus && mobileOpenBtn) {
            mobileOpenBtn.focus();
        }
    }

    if (mobileOpenBtn) {
        mobileOpenBtn.addEventListener('click', openMobileDrawer);
    }
    if (mobileCloseBtn) {
        mobileCloseBtn.addEventListener('click', () => closeMobileDrawer(true));
    }
    if (mobileBackdrop) {
        mobileBackdrop.addEventListener('click', () => closeMobileDrawer(true));
    }

    document.addEventListener('keydown', (e) => {
        if (!isDrawerOpen()) return;

        if (e.key === 'Escape') {
            closeMobileDrawer(true);
            return;
        }

        if (e.key === 'Tab') {
            const focusables = getDrawerFocusableElements();
            if (!focusables.length) return;
            const first = focusables[0];
            const last = focusables[focusables.length - 1];

            if (e.shiftKey && document.activeElement === first) {
                e.preventDefault();
                last.focus();
            } else if (!e.shiftKey && document.activeElement === last) {
                e.preventDefault();
                first.focus();
            }
        }
    });

    window.addEventListener('resize', () => {
        if (window.innerWidth >= 992 && isDrawerOpen()) {
            closeMobileDrawer(false);
        }
    });

    // 2. Scroll Progress, Navbar Blur State, Sliding Active Indicator, Floating Back-to-Top
    function updateNavIndicator() {
        if (!desktopNavList || !navIndicator) return;
        const activeLink = desktopNavList.querySelector('.vk-nav-link.active');
        if (!activeLink || window.innerWidth < 992) {
            navIndicator.classList.remove('is-ready');
            desktopNavList.classList.remove('has-indicator');
            return;
        }

        const style = window.getComputedStyle(activeLink);
        const padLeft = parseFloat(style.paddingLeft) || 0;
        const padRight = parseFloat(style.paddingRight) || 0;
        const left = activeLink.offsetLeft + padLeft;
        const width = Math.max(12, activeLink.offsetWidth - padLeft - padRight);

        desktopNavList.classList.add('has-indicator');
        navIndicator.style.width = `${width}px`;
        navIndicator.style.transform = `translateX(${left}px)`;
        navIndicator.classList.add('is-ready');
    }

    function handleScroll() {
        const scrollTop = window.scrollY || $(window).scrollTop();
        const docHeight = document.documentElement.scrollHeight - window.innerHeight;
        const progress = docHeight > 0 ? Math.min(100, (scrollTop / docHeight) * 100) : 0;

        $scrollProgressBar.css('width', progress + '%');

        if (scrollTop > 16) {
            $navbar.addClass('is-scrolled');
        } else {
            $navbar.removeClass('is-scrolled');
        }

        if (scrollTop > 420) {
            $floatingTopBtn.addClass('is-visible');
        } else {
            $floatingTopBtn.removeClass('is-visible');
        }

        const offsetPos = scrollTop + 135;
        let currentId = '#hero';
        $('main section[id]').each(function () {
            const $sec = $(this);
            const candidateId = '#' + $sec.attr('id');
            if ($desktopNavLinks.filter('[href="' + candidateId + '"]').length && $sec.offset().top <= offsetPos) {
                currentId = candidateId;
            }
        });

        if (scrollTop + window.innerHeight >= document.documentElement.scrollHeight - 16) {
            const $lastNavSection = $('main section[id]').filter(function () {
                return $desktopNavLinks.filter('[href="#' + $(this).attr('id') + '"]').length > 0;
            }).last();
            if ($lastNavSection.length) {
                currentId = '#' + $lastNavSection.attr('id');
            }
        }

        $allSectionNavLinks.removeClass('active').removeAttr('aria-current');
        $desktopNavLinks.filter('[href="' + currentId + '"]').addClass('active').attr('aria-current', 'page');
        $drawerNavLinks.filter('[href="' + currentId + '"]').addClass('active').attr('aria-current', 'page');
        updateNavIndicator();
    }

    $(window).on('scroll resize', handleScroll);
    if (document.fonts && document.fonts.ready) {
        document.fonts.ready.then(updateNavIndicator);
    }
    handleScroll();

    // 3. Smooth Anchor Navigation & Auto-close Mobile Drawer
    const vkMotion = window.VKMotion || null;
    const baseSelectors = vkMotion ? vkMotion.DEFAULT_REVEAL_SELECTORS : ['.reveal-up', '.reveal-left', '.reveal-right', '.reveal-scale', '.reveal-fade', '.smooth-fade', '.reveal-mask', '.image-reveal', '.stagger-item', '.text-reveal'];
    const customRevealSelectors = baseSelectors.concat(['#eduTimeline', '.vk-cta-anim-fade', '.vk-cta-anim-up', '.vk-cta-anim-fade-delay', '.vk-cta-anim-actions']);
    const revealSelector = customRevealSelectors.join(', ');

    if (vkMotion) {
        vkMotion.prepareTextReveals('.text-reveal[data-text-split="words"]');
        vkMotion.initPageLoader('#vkPageLoader');
    }

    $('a[href^="#"]').on('click', function (e) {
        const targetSelector = $(this).attr('href');
        if (!targetSelector || targetSelector === '#') return;
        const $target = $(targetSelector);
        if ($target.length) {
            e.preventDefault();
            $target.find(revealSelector).addClass('is-visible');

            const scrollToTarget = () => {
                const navOffset = $navbar.outerHeight() || 72;
                const targetTop = Math.max(0, $target[0].getBoundingClientRect().top + window.scrollY - navOffset - 8);
                window.scrollTo({
                    top: targetTop,
                    behavior: prefersReducedMotion ? 'auto' : 'smooth',
                });
            };

            if (isDrawerOpen()) {
                closeMobileDrawer(false);
                setTimeout(scrollToTarget, 180);
            } else {
                scrollToTarget();
            }
        }
    });

    // 0. Custom Page Loading Indicator (fallback when VKMotion unavailable)
    if (!vkMotion) {
        const pageLoader = document.getElementById('vkPageLoader');
        if (pageLoader) {
            const finishLoader = () => {
                pageLoader.classList.add('is-done');
                setTimeout(() => pageLoader.remove(), 650);
            };
            if (document.readyState === 'complete') {
                window.requestAnimationFrame(finishLoader);
            } else {
                window.addEventListener('load', finishLoader, { once: true });
                setTimeout(finishLoader, 1600);
            }
        }
    }

    // 4. Back to Top Controls
    $('#backToTopBtn, #floatingBackToTop').on('click', function () {
        window.scrollTo({
            top: 0,
            behavior: prefersReducedMotion ? 'auto' : 'smooth',
        });
    });

    // 5. Section-Specific IntersectionObserver Reveals & Skill Progress Bars
    const animatedEls = document.querySelectorAll(revealSelector);

    if (!prefersReducedMotion) {
        // Stagger hero editorial elements
        document.querySelectorAll('#hero .hero-stagger').forEach((item, idx) => {
            item.style.transitionDelay = `${Math.min(idx * 70, 420)}ms`;
        });

        // Hero animated developer role typewriter rotation
        const roleTyper = document.getElementById('heroRoleTyper');
        if (roleTyper && vkMotion && typeof vkMotion.typewriterCycle === 'function') {
            try {
                const roles = JSON.parse(roleTyper.getAttribute('data-roles') || '[]');
                const initialRole = (roleTyper.textContent || '').trim();
                if (initialRole && roles.length) {
                    const filtered = [initialRole].concat(roles.filter((r) => r !== initialRole));
                    vkMotion.typewriterCycle(roleTyper, filtered, {
                        typeMs: 52,
                        eraseMs: 28,
                        holdMs: 1950,
                        gapMs: 280,
                    });
                } else if (roles.length) {
                    vkMotion.typewriterCycle(roleTyper, roles);
                }
            } catch (err) {
                // Keep static server-rendered headline cleanly if JSON parsing fails
            }
        }

        // Stagger footer columns
        document.querySelectorAll('.vk-footer .reveal-up').forEach((item, idx) => {
            item.style.transitionDelay = `${Math.min(idx * 70, 210)}ms`;
        });

        // Stagger skill category panels & individual skill items
        document.querySelectorAll('.skill-bento-grid .skill-cat-panel').forEach((panel, idx) => {
            panel.style.transitionDelay = `${Math.min(idx * 70, 210)}ms`;
        });
        document.querySelectorAll('.skill-items-stack').forEach((stack) => {
            stack.querySelectorAll('.skill-stagger-item').forEach((item, idx) => {
                item.style.transitionDelay = `${Math.min(idx * 55, 275)}ms`;
            });
        });

        // Stagger project showcase cards
        document.querySelectorAll('.projects-stack .vk-project-showcase').forEach((card, idx) => {
            card.style.transitionDelay = `${Math.min(idx * 75, 225)}ms`;
        });

        // Stagger contact details and form field groups
        document.querySelectorAll('.contact-left-panel .contact-detail-item').forEach((item, idx) => {
            item.style.transitionDelay = `${Math.min(idx * 65, 195)}ms`;
        });
        document.querySelectorAll('#portfolioContactForm .contact-field-group').forEach((group, idx) => {
            group.style.transitionDelay = `${Math.min(idx * 55, 220)}ms`;
        });

        // Stagger certificate gallery items
        document.querySelectorAll('.cert-gallery-grid .cert-gallery-item').forEach((item, idx) => {
            item.style.transitionDelay = `${Math.min((idx % 3) * 70, 210)}ms`;
        });

        // Stagger education timeline items
        document.querySelectorAll('.edu-timeline .edu-timeline-item').forEach((item, idx) => {
            item.style.transitionDelay = `${Math.min(idx * 80, 260)}ms`;
        });

        // Stagger project technology stack tags
        document.querySelectorAll('.vk-project-tags-wrap').forEach((wrap) => {
            wrap.querySelectorAll('.vk-project-tag').forEach((tag, idx) => {
                tag.style.transitionDelay = `${Math.min(idx * 40, 320)}ms`;
            });
        });

        // Stagger career role cards and technology badges
        document.querySelectorAll('.vk-roles-grid .vk-role-card').forEach((card, idx) => {
            card.style.transitionDelay = `${Math.min((idx % 3) * 70, 210)}ms`;
        });
        document.querySelectorAll('.vk-role-tech-list').forEach((list) => {
            list.querySelectorAll('.vk-role-tech').forEach((badge, idx) => {
                badge.style.transitionDelay = `${Math.min(idx * 35, 245)}ms`;
            });
        });
    }

    let skillsAnimated = false;
    const $skillBars = $('.skill-progress-bar');
    if (!prefersReducedMotion && $skillBars.length) {
        $skillBars.css('width', '0%');
    }

    function animateSkillsIfVisible() {
        if (skillsAnimated || !$skillBars.length) return;
        const skillsEl = document.getElementById('skills');
        if (!skillsEl) return;
        const rect = skillsEl.getBoundingClientRect();
        if (rect.top <= window.innerHeight - 60) {
            skillsAnimated = true;
            $skillBars.each(function () {
                const target = $(this).data('target-width');
                if (target) {
                    $(this).css('width', target);
                }
            });
        }
    }

    function revealVisibleElements() {
        const thresholdY = window.innerHeight + 60;
        animatedEls.forEach((el) => {
            if (el.getBoundingClientRect().top <= thresholdY) {
                el.classList.add('is-visible');
            }
        });
        animateSkillsIfVisible();
    }

    if (vkMotion) {
        vkMotion.initObserver(customRevealSelectors, animateSkillsIfVisible);
        animateSkillsIfVisible();
        $(window).on('scroll', animateSkillsIfVisible);
    } else if (!prefersReducedMotion && 'IntersectionObserver' in window) {
        const observer = new IntersectionObserver(
            (entries, obs) => {
                entries.forEach((entry) => {
                    if (entry.isIntersecting) {
                        entry.target.classList.add('is-visible');
                        obs.unobserve(entry.target);
                    }
                });
                animateSkillsIfVisible();
            },
            { threshold: 0.02, rootMargin: '0px 0px 60px 0px' }
        );
        animatedEls.forEach((el) => observer.observe(el));
        $(window).on('scroll', revealVisibleElements);
        revealVisibleElements();
    } else {
        animatedEls.forEach((el) => el.classList.add('is-visible'));
        $skillBars.each(function () {
            const target = $(this).data('target-width');
            if (target) $(this).css('width', target);
        });
    }

    // 5b. Subtle Desktop-Only Magnetic Buttons & Pointer Aura
    const isFinePointer = window.matchMedia('(hover: hover) and (pointer: fine)').matches;
    if (isFinePointer && !prefersReducedMotion) {
        document.querySelectorAll('.btn-magnetic').forEach((btn) => {
            btn.addEventListener('mousemove', (e) => {
                const rect = btn.getBoundingClientRect();
                const relX = (e.clientX - rect.left) / rect.width - 0.5;
                const relY = (e.clientY - rect.top) / rect.height - 0.5;
                btn.style.transform = `translate3d(${(relX * 6).toFixed(2)}px, ${(relY * 5 - 1).toFixed(2)}px, 0)`;
            });
            btn.addEventListener('mouseleave', () => {
                btn.style.transform = '';
            });
        });

        const pointerAura = document.getElementById('vkPointerAura');
        if (pointerAura) {
            let auraX = -999;
            let auraY = -999;
            let auraScheduled = false;

            document.addEventListener('mousemove', (e) => {
                auraX = e.clientX - 170;
                auraY = e.clientY - 170;
                if (!auraScheduled) {
                    auraScheduled = true;
                    window.requestAnimationFrame(() => {
                        pointerAura.style.transform = `translate3d(${auraX}px, ${auraY}px, 0)`;
                        auraScheduled = false;
                    });
                }
            }, { passive: true });
        }

        // Subtle desktop mouse-follow tilt on Hero portrait frame
        const heroPortraitTilt = document.getElementById('heroPortraitTilt');
        if (heroPortraitTilt) {
            heroPortraitTilt.addEventListener('mousemove', (e) => {
                const rect = heroPortraitTilt.getBoundingClientRect();
                const normX = (e.clientX - rect.left) / rect.width - 0.5;
                const normY = (e.clientY - rect.top) / rect.height - 0.5;
                const tiltX = (-normY * 4.2).toFixed(2);
                const tiltY = (normX * 4.2).toFixed(2);
                heroPortraitTilt.style.transform = `perspective(900px) rotateX(${tiltX}deg) rotateY(${tiltY}deg)`;
            });
            heroPortraitTilt.addEventListener('mouseleave', () => {
                heroPortraitTilt.style.transform = '';
            });
        }
    }

    // 5c. Scroll-Driven Experience Timeline Progress & About Card Subtle Parallax
    if (!prefersReducedMotion) {
        const expTimeline = document.getElementById('expTimeline');
        const aboutParallaxCard = document.querySelector('#about .about-info-column');
        let scrollFxScheduled = false;

        function updateScrollEffects() {
            scrollFxScheduled = false;
            const viewH = window.innerHeight || 800;

            if (expTimeline) {
                const rect = expTimeline.getBoundingClientRect();
                const total = rect.height + viewH * 0.35;
                const passed = viewH * 0.72 - rect.top;
                const progress = total > 0 ? Math.max(0.08, Math.min(1, passed / total)) : 1;
                expTimeline.style.setProperty('--exp-progress', progress.toFixed(3));
            }

            if (aboutParallaxCard && isFinePointer && window.innerWidth >= 992) {
                const rect = aboutParallaxCard.getBoundingClientRect();
                const centerOffset = (rect.top + rect.height / 2 - viewH / 2) / viewH;
                const shiftY = Math.max(-14, Math.min(14, centerOffset * -18));
                aboutParallaxCard.style.transform = `translate3d(0, ${shiftY.toFixed(1)}px, 0)`;
            } else if (aboutParallaxCard) {
                aboutParallaxCard.style.transform = '';
            }
        }

        function scheduleScrollEffects() {
            if (!scrollFxScheduled) {
                scrollFxScheduled = true;
                window.requestAnimationFrame(updateScrollEffects);
            }
        }

        if (expTimeline || aboutParallaxCard) {
            window.addEventListener('scroll', scheduleScrollEffects, { passive: true });
            window.addEventListener('resize', scheduleScrollEffects, { passive: true });
            updateScrollEffects();
        }
    }

    // 6. Certification Lightbox Preview Modal
    $(document).on('click', '.js-cert-preview', function () {
        const $btn = $(this);
        const title = $btn.data('cert-title') || 'Certificate';
        const issuer = $btn.data('cert-issuer') || '';
        const date = $btn.data('cert-date') || '';
        const imgUrl = $btn.data('cert-img') || '';
        const credUrl = $btn.data('cert-url') || '';

        $('#certPreviewModalTitle').text(title);
        $('#certPreviewModalMeta').text([issuer, date].filter(Boolean).join(' • '));
        $('#certPreviewModalImg').attr({ src: imgUrl, alt: title });

        const $verifyLink = $('#certPreviewModalLink');
        if (credUrl) {
            $verifyLink.attr('href', credUrl).removeClass('d-none');
        } else {
            $verifyLink.attr('href', '#').addClass('d-none');
        }
    });

    // 7. AJAX Contact Form Submission
    const $contactForm = $('#portfolioContactForm');
    const $alertContainer = $('#contactAlertContainer');
    const $submitBtn = $('#contactSubmitBtn');

    function showContactAlert(type, message) {
        const alertHtml = `
            <div class="alert alert-${type} alert-dismissible fade show" role="alert">
                ${$('<div>').text(message).html()}
                <button type="button" class="btn-close" data-bs-dismiss="alert" aria-label="Close"></button>
            </div>
        `;
        $alertContainer.html(alertHtml);
    }

    $contactForm.find('input, textarea').on('input', function () {
        const $field = $(this);
        if ($field.hasClass('is-invalid')) {
            $field.removeClass('is-invalid');
            $field.closest('.contact-field-group').find('.invalid-feedback').remove();
        }
    });

    // If a server-rendered POST returned alerts or field errors, scroll #contact into view cleanly
    if ($contactForm.length && ($alertContainer.find('.alert').length || $contactForm.find('.is-invalid, .invalid-feedback').length)) {
        const contactSection = document.getElementById('contact');
        if (contactSection) {
            $(contactSection).find(revealSelector).addClass('is-visible');
            setTimeout(() => {
                const navOffset = $navbar.outerHeight() || 72;
                const targetTop = Math.max(0, contactSection.getBoundingClientRect().top + window.scrollY - navOffset - 8);
                window.scrollTo({ top: targetTop, behavior: 'auto' });
            }, 80);
        }
    }

    $contactForm.on('submit', function (e) {
        e.preventDefault();
        $alertContainer.empty();
        $contactForm.find('.is-invalid').removeClass('is-invalid');
        $contactForm.find('.invalid-feedback').remove();

        const originalHtml = $submitBtn.html();
        $submitBtn.prop('disabled', true).html(
            '<span class="spinner-border spinner-border-sm me-2" role="status" aria-hidden="true"></span>Sending...'
        );

        $.ajax({
            url: window.location.pathname,
            type: 'POST',
            data: $contactForm.serialize(),
            headers: { 'X-Requested-With': 'XMLHttpRequest' },
            success: function (res) {
                if (res.success) {
                    showContactAlert('success', res.message);
                    $contactForm[0].reset();
                } else {
                    showContactAlert('danger', res.message || 'Unable to submit message.');
                }
            },
            error: function (xhr) {
                if (xhr.status === 403) {
                    showContactAlert('danger', 'Security token expired or invalid. Please refresh the page and try again.');
                    return;
                }

                const data = xhr.responseJSON || {};
                const extraErrors = [];

                if (data.errors) {
                    Object.keys(data.errors).forEach((field) => {
                        const msgText = Array.isArray(data.errors[field]) ? data.errors[field].join(' ') : String(data.errors[field]);
                        const $input = $contactForm.find(`[name="${field}"]`);
                        const isVisibleField = $input.length && !$input.closest('.hp-wrapper').length;
                        if (isVisibleField) {
                            $input.addClass('is-invalid');
                            $input.after(`<div class="invalid-feedback d-block ajax-error">${$('<div>').text(msgText).html()}</div>`);
                        } else if (msgText) {
                            extraErrors.push(msgText);
                        }
                    });
                }

                const bannerMessage = extraErrors.length && !data.errors.name && !data.errors.email && !data.errors.subject && !data.errors.message
                    ? extraErrors.join(' ')
                    : (data.message || 'Please check the form fields and correct any errors.');
                showContactAlert('danger', bannerMessage);
            },
            complete: function () {
                $submitBtn.prop('disabled', false).html(originalHtml);
            },
        });
    });
});
