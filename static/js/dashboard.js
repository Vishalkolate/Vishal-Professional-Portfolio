// Custom Admin Dashboard Interactive Scripts

(function () {
    function hideBrokenDashboardPreview(img) {
        if (!img || !img.dataset || !img.dataset.fallbackHide) return;
        const fallback = document.getElementById(img.dataset.fallbackHide);
        img.classList.add('d-none');
        if (fallback) fallback.classList.remove('d-none');
    }

    document.addEventListener(
        'error',
        (event) => {
            if (event.target && event.target.tagName === 'IMG') {
                hideBrokenDashboardPreview(event.target);
            }
        },
        true
    );

    document.addEventListener('DOMContentLoaded', () => {
        document.querySelectorAll('img[data-fallback-hide]').forEach((img) => {
            if (img.getAttribute('src') && img.complete && img.naturalWidth === 0) {
                hideBrokenDashboardPreview(img);
            }
        });
    });
})();

document.addEventListener('DOMContentLoaded', () => {
    const htmlEl = document.documentElement;
    const body = document.body;
    const prefersReducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

    // 1. Sidebar Collapse & Mobile Drawer
    const sidebarToggleBtn = document.getElementById('sidebarToggleBtn');
    const sidebarBackdrop = document.getElementById('sidebarBackdrop');
    const DESKTOP_BREAKPOINT = 992;
    const SIDEBAR_STORAGE_KEY = 'vishal_dash_sidebar_collapsed';

    if (window.innerWidth >= DESKTOP_BREAKPOINT && localStorage.getItem(SIDEBAR_STORAGE_KEY) === 'true') {
        body.classList.add('sidebar-collapsed');
    }

    if (sidebarToggleBtn) {
        sidebarToggleBtn.addEventListener('click', () => {
            if (window.innerWidth < DESKTOP_BREAKPOINT) {
                body.classList.toggle('sidebar-mobile-open');
            } else {
                body.classList.toggle('sidebar-collapsed');
                localStorage.setItem(SIDEBAR_STORAGE_KEY, body.classList.contains('sidebar-collapsed'));
            }
        });
    }

    if (sidebarBackdrop) {
        sidebarBackdrop.addEventListener('click', () => {
            body.classList.remove('sidebar-mobile-open');
        });
    }

    document.addEventListener('keydown', (event) => {
        if (event.key === 'Escape') {
            body.classList.remove('sidebar-mobile-open');
        }
    });

    // 2. Dark / Light Mode Toggle
    const THEME_STORAGE_KEY = 'vishal_dash_theme';
    const themeToggleBtn = document.getElementById('themeToggleBtn');

    function syncThemeIcon(theme) {
        if (!themeToggleBtn) return;
        const icon = themeToggleBtn.querySelector('i');
        if (icon) {
            icon.className = theme === 'light' ? 'bi bi-moon-stars' : 'bi bi-sun';
        }
        themeToggleBtn.setAttribute(
            'title',
            theme === 'light' ? 'Switch to Dark Mode' : 'Switch to Light Mode'
        );
    }

    function applyTheme(theme) {
        htmlEl.setAttribute('data-dash-theme', theme);
        htmlEl.setAttribute('data-bs-theme', theme);
        localStorage.setItem(THEME_STORAGE_KEY, theme);
        syncThemeIcon(theme);
        renderDashboardCharts();
    }

    const currentTheme = htmlEl.getAttribute('data-dash-theme') || 'dark';
    syncThemeIcon(currentTheme);

    if (themeToggleBtn) {
        themeToggleBtn.addEventListener('click', () => {
            const active = htmlEl.getAttribute('data-dash-theme') || 'dark';
            applyTheme(active === 'dark' ? 'light' : 'dark');
        });
    }

    // 3. Topbar Quick Search Routing
    const quickSearchForm = document.getElementById('topbarQuickSearchForm');
    const quickSearchTarget = document.getElementById('quickSearchTarget');
    if (quickSearchForm && quickSearchTarget) {
        quickSearchForm.addEventListener('submit', () => {
            quickSearchForm.action = quickSearchTarget.value;
        });
    }

    // 4. Password Visibility Toggle on Login Page
    const togglePasswordBtn = document.getElementById('togglePasswordBtn');
    const passwordInput = document.getElementById('id_password');
    if (togglePasswordBtn && passwordInput) {
        togglePasswordBtn.addEventListener('click', () => {
            const isPassword = passwordInput.type === 'password';
            passwordInput.type = isPassword ? 'text' : 'password';
            const icon = togglePasswordBtn.querySelector('i');
            if (icon) {
                icon.className = isPassword ? 'bi bi-eye-slash' : 'bi bi-eye';
            }
        });
    }

    // 5. Delete Confirmation Modal Wiring
    const deleteModal = document.getElementById('confirmDeleteModal');
    if (deleteModal) {
        deleteModal.addEventListener('show.bs.modal', (event) => {
            const triggerBtn = event.relatedTarget;
            if (!triggerBtn) return;
            const deleteUrl = triggerBtn.getAttribute('data-delete-url') || '';
            const deleteLabel = triggerBtn.getAttribute('data-delete-label') || 'this item';

            const form = document.getElementById('confirmDeleteForm');
            const nameEl = document.getElementById('deleteItemName');
            if (form) form.action = deleteUrl;
            if (nameEl) nameEl.textContent = deleteLabel;
        });
    }

    // 6. Animated Statistics Counters & Shared Reveal Motion
    if (window.VKMotion) {
        window.VKMotion.prepareTextReveals('.text-reveal[data-text-split="words"]');
        window.VKMotion.applyStagger('.row', '.stagger-item', 45, 270, 0);
        window.VKMotion.initObserver();
    }

    const counterEls = document.querySelectorAll('[data-count]');
    counterEls.forEach((el) => {
        if (window.VKMotion) {
            window.VKMotion.animateCounter(el, 650);
            return;
        }
        const target = parseInt(el.getAttribute('data-count'), 10);
        if (Number.isNaN(target) || prefersReducedMotion || target === 0) {
            return;
        }
        const duration = 650;
        const start = performance.now();
        const step = (now) => {
            const progress = Math.min(1, (now - start) / duration);
            const eased = 1 - Math.pow(1 - progress, 3);
            el.textContent = String(Math.round(target * eased));
            if (progress < 1) {
                window.requestAnimationFrame(step);
            } else {
                el.textContent = String(target);
            }
        };
        window.requestAnimationFrame(step);
    });

    // 7. Interactive Canvas Charts on Overview
    function getChartPalette() {
        const isLight = (htmlEl.getAttribute('data-dash-theme') || 'dark') === 'light';
        return {
            text: isLight ? '#475569' : '#94A3B8',
            grid: isLight ? 'rgba(15, 23, 42, 0.08)' : 'rgba(148, 163, 184, 0.14)',
            donutHole: isLight ? '#FFFFFF' : '#0D1528',
            donutTitle: isLight ? '#0F172A' : '#F8FAFC',
            bars: ['#2563EB', '#22D3EE', '#3B82F6', '#0EA5E9', '#38BDF8', '#6366F1', '#14B8A6', '#F43F5E'],
        };
    }

    function setupHiDpiCanvas(canvas) {
        const rect = canvas.parentElement.getBoundingClientRect();
        const dpr = window.devicePixelRatio || 1;
        canvas.width = Math.max(260, Math.floor(rect.width * dpr));
        canvas.height = Math.max(200, Math.floor(rect.height * dpr));
        const ctx = canvas.getContext('2d');
        ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
        return { ctx, width: rect.width, height: rect.height };
    }

    function drawBarChart(canvas, items, tooltipEl) {
        if (!canvas || !items || !items.length) return;
        const { ctx, width, height } = setupHiDpiCanvas(canvas);
        const palette = getChartPalette();
        const pad = { top: 20, right: 16, bottom: 42, left: 32 };
        const plotW = width - pad.left - pad.right;
        const plotH = height - pad.top - pad.bottom;
        const maxVal = Math.max(4, ...items.map((i) => i.count));
        const barRegions = [];

        ctx.clearRect(0, 0, width, height);

        // Grid lines
        ctx.strokeStyle = palette.grid;
        ctx.lineWidth = 1;
        ctx.fillStyle = palette.text;
        ctx.font = '11px Inter, sans-serif';
        ctx.textAlign = 'right';
        for (let step = 0; step <= 4; step += 1) {
            const y = pad.top + (plotH * step) / 4;
            const val = Math.round(maxVal * (1 - step / 4));
            ctx.beginPath();
            ctx.moveTo(pad.left, y);
            ctx.lineTo(width - pad.right, y);
            ctx.stroke();
            ctx.fillText(String(val), pad.left - 8, y + 4);
        }

        const slotW = plotW / items.length;
        const barW = Math.min(34, slotW * 0.55);

        items.forEach((item, idx) => {
            const x = pad.left + idx * slotW + (slotW - barW) / 2;
            const barH = (item.count / maxVal) * plotH;
            const y = pad.top + plotH - barH;
            const grad = ctx.createLinearGradient(x, y, x, pad.top + plotH);
            grad.addColorStop(0, palette.bars[idx % palette.bars.length]);
            grad.addColorStop(1, 'rgba(37, 99, 235, 0.35)');

            ctx.fillStyle = grad;
            ctx.beginPath();
            if (ctx.roundRect) {
                ctx.roundRect(x, y, barW, Math.max(2, barH), [6, 6, 0, 0]);
            } else {
                ctx.rect(x, y, barW, Math.max(2, barH));
            }
            ctx.fill();

            ctx.fillStyle = palette.text;
            ctx.textAlign = 'center';
            ctx.font = '11px Inter, sans-serif';
            const shortLabel = item.label.length > 8 ? `${item.label.slice(0, 7)}.` : item.label;
            ctx.fillText(shortLabel, x + barW / 2, height - 14);

            barRegions.push({ x, y, w: barW, h: plotH, label: item.label, count: item.count });
        });

        canvas.onmousemove = (e) => {
            if (!tooltipEl) return;
            const rect = canvas.getBoundingClientRect();
            const mx = e.clientX - rect.left;
            const my = e.clientY - rect.top;
            const hit = barRegions.find((r) => mx >= r.x && mx <= r.x + r.w && my >= pad.top && my <= pad.top + plotH);
            if (hit) {
                tooltipEl.textContent = `${hit.label}: ${hit.count}`;
                tooltipEl.style.left = `${hit.x + hit.w / 2}px`;
                tooltipEl.style.top = `${pad.top + 8}px`;
                tooltipEl.style.opacity = '1';
            } else {
                tooltipEl.style.opacity = '0';
            }
        };
        canvas.onmouseleave = () => {
            if (tooltipEl) tooltipEl.style.opacity = '0';
        };
    }

    function drawDonutChart(canvas, items, tooltipEl) {
        if (!canvas) return;
        const { ctx, width, height } = setupHiDpiCanvas(canvas);
        const palette = getChartPalette();
        const total = (items || []).reduce((sum, i) => sum + i.count, 0);
        const cx = width * 0.36;
        const cy = height * 0.5;
        const radius = Math.min(cx - 16, cy - 16, 86);
        const innerRadius = radius * 0.58;

        ctx.clearRect(0, 0, width, height);

        if (!total) {
            ctx.fillStyle = palette.text;
            ctx.font = '13px Inter, sans-serif';
            ctx.textAlign = 'center';
            ctx.fillText('No active skills yet', width / 2, height / 2);
            return;
        }

        let startAngle = -Math.PI / 2;
        const slices = [];

        items.forEach((item, idx) => {
            const sliceAngle = (item.count / total) * Math.PI * 2;
            const endAngle = startAngle + sliceAngle;
            ctx.beginPath();
            ctx.moveTo(cx, cy);
            ctx.arc(cx, cy, radius, startAngle, endAngle);
            ctx.closePath();
            ctx.fillStyle = palette.bars[idx % palette.bars.length];
            ctx.fill();
            slices.push({
                start: startAngle,
                end: endAngle,
                label: item.label,
                count: item.count,
                color: palette.bars[idx % palette.bars.length],
            });
            startAngle = endAngle;
        });

        // Inner donut cutout
        ctx.beginPath();
        ctx.arc(cx, cy, innerRadius, 0, Math.PI * 2);
        ctx.fillStyle = palette.donutHole;
        ctx.fill();

        // Center total
        ctx.fillStyle = palette.donutTitle;
        ctx.font = '700 20px "Plus Jakarta Sans", sans-serif';
        ctx.textAlign = 'center';
        ctx.fillText(String(total), cx, cy + 4);
        ctx.fillStyle = palette.text;
        ctx.font = '11px Inter, sans-serif';
        ctx.fillText('Skills', cx, cy + 20);

        // Legend on right
        const legendX = cx + radius + 24;
        let legendY = cy - (items.length * 22) / 2 + 10;
        ctx.textAlign = 'left';
        items.forEach((item, idx) => {
            ctx.fillStyle = palette.bars[idx % palette.bars.length];
            ctx.fillRect(legendX, legendY - 9, 10, 10);
            ctx.fillStyle = palette.text;
            ctx.font = '12px Inter, sans-serif';
            ctx.fillText(`${item.label} (${item.count})`, legendX + 16, legendY);
            legendY += 22;
        });

        canvas.onmousemove = (e) => {
            if (!tooltipEl) return;
            const rect = canvas.getBoundingClientRect();
            const mx = e.clientX - rect.left;
            const my = e.clientY - rect.top;
            const dx = mx - cx;
            const dy = my - cy;
            const dist = Math.hypot(dx, dy);
            if (dist >= innerRadius && dist <= radius) {
                let angle = Math.atan2(dy, dx);
                if (angle < -Math.PI / 2) angle += Math.PI * 2;
                const hit = slices.find((s) => angle >= s.start && angle <= s.end);
                if (hit) {
                    tooltipEl.textContent = `${hit.label}: ${hit.count}`;
                    tooltipEl.style.left = `${mx}px`;
                    tooltipEl.style.top = `${my}px`;
                    tooltipEl.style.opacity = '1';
                    return;
                }
            }
            tooltipEl.style.opacity = '0';
        };
        canvas.onmouseleave = () => {
            if (tooltipEl) tooltipEl.style.opacity = '0';
        };
    }

    function renderDashboardCharts() {
        const dataEl = document.getElementById('dashboardChartData');
        if (!dataEl) return;
        try {
            const chartData = JSON.parse(dataEl.textContent);
            drawBarChart(
                document.getElementById('contentOverviewChart'),
                chartData.content_overview,
                document.getElementById('contentChartTooltip')
            );
            drawDonutChart(
                document.getElementById('skillsCategoryChart'),
                chartData.skills_by_category,
                document.getElementById('skillsChartTooltip')
            );
        } catch (err) {
            // Ignore malformed chart payload
        }
    }

    renderDashboardCharts();
    window.addEventListener('resize', renderDashboardCharts);
});
