(function () {
    "use strict";

    var STORAGE_KEY = "dentour-theme";
    var OVERLAY_ID = "global-loading-overlay";
    var OVERLAY_SAFETY_TIMEOUT_MS = 15000;
    var overlaySafetyTimer = null;

    function ensureLoadingOverlay() {
        var existing = document.getElementById(OVERLAY_ID);
        if (existing) {
            return existing;
        }
        if (!document.body) {
            return null;
        }
        var overlay = document.createElement("div");
        overlay.className = "loading-overlay";
        overlay.id = OVERLAY_ID;
        overlay.setAttribute("role", "status");
        overlay.setAttribute("aria-live", "polite");
        overlay.setAttribute("aria-hidden", "true");

        var box = document.createElement("div");
        box.className = "loading-box";

        var brand = document.createElement("p");
        brand.className = "loading-brand";
        brand.textContent = "Dentour Protocol";

        var icon = document.createElement("img");
        icon.src = "/static/loading-icon.png";
        icon.alt = "Cargando";
        icon.className = "loading-icon";

        var text = document.createElement("p");
        text.className = "loading-text";
        text.textContent = "Cargando…";

        var credit = document.createElement("p");
        credit.className = "loading-credit";
        credit.textContent = "Rialtower Productions";

        box.appendChild(brand);
        box.appendChild(icon);
        box.appendChild(text);
        box.appendChild(credit);
        overlay.appendChild(box);
        document.body.appendChild(overlay);
        return overlay;
    }

    function showLoadingOverlay(message) {
        var overlay = ensureLoadingOverlay();
        if (!overlay) {
            return;
        }
        if (overlaySafetyTimer !== null) {
            clearTimeout(overlaySafetyTimer);
        }
        var label = overlay.querySelector(".loading-text");
        if (label) {
            label.textContent = message || "Cargando…";
        }
        overlay.classList.add("is-visible");
        overlay.setAttribute("aria-hidden", "false");
        overlaySafetyTimer = setTimeout(function () {
            hideLoadingOverlay();
        }, OVERLAY_SAFETY_TIMEOUT_MS);
    }

    function hideLoadingOverlay() {
        if (overlaySafetyTimer !== null) {
            clearTimeout(overlaySafetyTimer);
            overlaySafetyTimer = null;
        }
        var overlay = document.getElementById(OVERLAY_ID);
        if (!overlay) {
            return;
        }
        overlay.classList.remove("is-visible");
        overlay.setAttribute("aria-hidden", "true");
    }

    function resolveFormLoadingMessage(form) {
        var action = (form.getAttribute("action") || "").toLowerCase();
        if (action.indexOf("/ejecutar_ingesta") !== -1) {
            return "Descargando datos históricos…";
        }
        return "Cargando…";
    }

    var PLOTLY_PALETTES = {
        dark: {
            paper: "#121826",
            plot: "#0b0f17",
            text: "#e6edf3",
            muted: "#9aa7b8",
            grid: "#263147"
        },
        light: {
            paper: "#ffffff",
            plot: "#f4f6f9",
            text: "#0f172a",
            muted: "#475569",
            grid: "#d5dde7"
        }
    };

    function readStoredTheme() {
        try {
            var value = localStorage.getItem(STORAGE_KEY);
            return value === "light" || value === "dark" ? value : "dark";
        } catch (_err) {
            return "dark";
        }
    }

    function saveTheme(theme) {
        try {
            localStorage.setItem(STORAGE_KEY, theme);
        } catch (_err) {
            /* ignore storage restrictions */
        }
    }

    function updateButtons(theme) {
        var buttons = document.querySelectorAll("[data-theme-toggle]");
        var label = theme === "light" ? "☀️ Claro" : "🌙 Oscuro";
        var aria = theme === "light" ? "Cambiar a modo oscuro" : "Cambiar a modo claro";
        for (var i = 0; i < buttons.length; i++) {
            buttons[i].textContent = label;
            buttons[i].setAttribute("aria-label", aria);
            buttons[i].setAttribute("title", aria);
            buttons[i].setAttribute("aria-pressed", theme === "light" ? "true" : "false");
        }
    }

    function syncPlotlyTheme(theme) {
        if (!window.Plotly || typeof window.Plotly.relayout !== "function") {
            return;
        }
        var palette = PLOTLY_PALETTES[theme] || PLOTLY_PALETTES.dark;
        var charts = document.querySelectorAll(".plotly-graph-div");
        for (var i = 0; i < charts.length; i++) {
            var gd = charts[i];
            var update = {
                paper_bgcolor: palette.paper,
                plot_bgcolor: palette.plot,
                "font.color": palette.text
            };
            var layoutKeys = gd.layout ? Object.keys(gd.layout) : [];
            for (var j = 0; j < layoutKeys.length; j++) {
                var key = layoutKeys[j];
                if (/^[xy]axis\d*$/.test(key)) {
                    update[key + ".gridcolor"] = palette.grid;
                    update[key + ".zerolinecolor"] = palette.grid;
                    update[key + ".linecolor"] = palette.grid;
                    update[key + ".tickfont.color"] = palette.muted;
                    update[key + ".title.font.color"] = palette.text;
                }
            }
            try {
                window.Plotly.relayout(gd, update);
            } catch (_err) {
                /* ignore if chart not ready yet */
            }
        }
    }

    function applyTheme(theme) {
        document.documentElement.setAttribute("data-theme", theme);
        updateButtons(theme);
        syncPlotlyTheme(theme);
    }

    function bindToggles() {
        var current = document.documentElement.getAttribute("data-theme") || readStoredTheme();
        applyTheme(current);

        var buttons = document.querySelectorAll("[data-theme-toggle]");
        for (var i = 0; i < buttons.length; i++) {
            buttons[i].addEventListener("click", function () {
                var active = document.documentElement.getAttribute("data-theme") || "dark";
                var next = active === "light" ? "dark" : "light";
                saveTheme(next);
                applyTheme(next);
            });
        }
    }

    function bindLoadingForms() {
        var forms = document.querySelectorAll("form[data-loading-form]");
        for (var i = 0; i < forms.length; i++) {
            (function (form) {
                form.addEventListener("submit", function (event) {
                    if (form.dataset.submitting === "true") {
                        event.preventDefault();
                        return;
                    }
                    form.dataset.submitting = "true";

                    var submitter = event.submitter || form.querySelector('button[type="submit"]');
                    var loadingText = form.getAttribute("data-loading-text") || "Cargando…";
                    var hint = form.querySelector("[data-loading-hint]");
                    if (hint) {
                        hint.textContent = "Procesando solicitud, espera un momento…";
                        hint.classList.remove("hidden");
                    }
                    showLoadingOverlay(resolveFormLoadingMessage(form));

                    // Diferir la deshabilitación para que el navegador incluya name/value del botón pulsado
                    setTimeout(function () {
                        if (submitter) {
                            submitter.dataset.originalHtml = submitter.innerHTML;
                            submitter.innerHTML = '<span class="btn-spinner" aria-hidden="true"></span> ' + loadingText;
                            submitter.classList.add("is-loading");
                        }
                        var buttons = form.querySelectorAll('button[type="submit"]');
                        for (var j = 0; j < buttons.length; j++) {
                            buttons[j].disabled = true;
                        }
                    }, 0);
                });
            })(forms[i]);
        }

        window.addEventListener("pageshow", function () {
            hideLoadingOverlay();
            for (var i = 0; i < forms.length; i++) {
                var form = forms[i];
                delete form.dataset.submitting;
                var hint = form.querySelector("[data-loading-hint]");
                if (hint) {
                    hint.classList.add("hidden");
                }
                var buttons = form.querySelectorAll('button[type="submit"]');
                for (var j = 0; j < buttons.length; j++) {
                    buttons[j].disabled = false;
                    buttons[j].classList.remove("is-loading");
                    if (buttons[j].dataset.originalHtml) {
                        buttons[j].innerHTML = buttons[j].dataset.originalHtml;
                        delete buttons[j].dataset.originalHtml;
                    }
                }
            }
        });
    }

    function bindIngestModeToggle() {
        var radios = document.querySelectorAll('input[name="ingest_mode"][data-ingest-mode]');
        if (!radios.length) {
            return;
        }
        var singleBox = document.querySelector("[data-ingest-single]");
        var rangeBox = document.querySelector("[data-ingest-range]");

        function setSectionActive(box, active) {
            if (!box) {
                return;
            }
            box.classList.toggle("hidden", !active);
            var inputs = box.querySelectorAll("input");
            for (var i = 0; i < inputs.length; i++) {
                inputs[i].disabled = !active;
                inputs[i].required = active;
            }
        }

        function sync() {
            var mode = "single";
            for (var i = 0; i < radios.length; i++) {
                if (radios[i].checked) {
                    mode = radios[i].value;
                }
            }
            setSectionActive(singleBox, mode === "single");
            setSectionActive(rangeBox, mode === "range");
        }

        for (var i = 0; i < radios.length; i++) {
            radios[i].addEventListener("change", sync);
        }
        sync();
    }

    applyTheme(readStoredTheme());

    function bindSessionControls() {
        var panel = document.querySelector(".session-panel");
        if (!panel) {
            return;
        }
        var timesBox = panel.querySelector("[data-session-times]");
        var startInput = document.getElementById("session-start");
        var endInput = document.getElementById("session-end");
        var summary = panel.querySelector("[data-session-summary]");
        var buttons = panel.querySelectorAll(".session-button[data-session-start]");

        for (var i = 0; i < buttons.length; i++) {
            buttons[i].addEventListener("click", function (event) {
                var code = this.value;
                if (code === "custom") {
                    if (timesBox && timesBox.classList.contains("hidden")) {
                        event.preventDefault();
                        for (var j = 0; j < buttons.length; j++) {
                            buttons[j].classList.remove("active");
                        }
                        this.classList.add("active");
                        timesBox.classList.remove("hidden");
                        if (summary) {
                            summary.textContent = "· Personalizada (elige horas y pulsa Aplicar)";
                        }
                        if (startInput) {
                            startInput.focus();
                        }
                    }
                    return;
                }
                var s = this.getAttribute("data-session-start");
                var e = this.getAttribute("data-session-end");
                if (startInput && s) {
                    startInput.value = s;
                }
                if (endInput && e) {
                    endInput.value = e;
                }
                if (summary) {
                    if (code === "full_day") {
                        summary.textContent = "· Día completo (Hora Colombia)";
                    } else if (s && e) {
                        summary.textContent = "· " + s + "–" + e + " (Hora Colombia)";
                    }
                }
            });
        }
    }

    function bindGlobalLoadingOverlay() {
        ensureLoadingOverlay();

        document.addEventListener("submit", function (event) {
            var form = event.target;
            if (!form || form.tagName !== "FORM") {
                return;
            }
            if (form.dataset.submitting === "true") {
                return;
            }
            showLoadingOverlay(resolveFormLoadingMessage(form));
        }, true);

        document.addEventListener("click", function (event) {
            if (event.button !== 0) {
                return;
            }
            if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) {
                return;
            }
            var target = event.target;
            var link = target && typeof target.closest === "function" ? target.closest("a[href]") : null;
            if (!link) {
                return;
            }
            if (link.getAttribute("target") === "_blank" || link.hasAttribute("download")) {
                return;
            }
            if (link.classList.contains("disabled") || link.getAttribute("aria-disabled") === "true") {
                return;
            }
            var rawHref = (link.getAttribute("href") || "").trim();
            if (!rawHref || rawHref.charAt(0) === "#" || /^(mailto:|tel:|javascript:)/i.test(rawHref)) {
                return;
            }
            var url;
            try {
                url = new URL(rawHref, window.location.href);
            } catch (_err) {
                return;
            }
            if (url.origin !== window.location.origin) {
                return;
            }
            if (url.pathname === window.location.pathname && url.search === window.location.search && url.hash) {
                return;
            }
            showLoadingOverlay("Cargando…");
        }, true);

        window.addEventListener("pageshow", hideLoadingOverlay);
    }

    function ensureGlobalFooter() {
        if (!document.body) {
            return;
        }
        if (document.getElementById("global-dentour-footer")) {
            return;
        }
        // Evita duplicar el pie de página cuando /welcome ya muestra su propio copyright.
        if (document.querySelector(".welcome-footer")) {
            return;
        }
        var footer = document.createElement("footer");
        footer.id = "global-dentour-footer";
        footer.className = "global-footer";

        var line1 = document.createElement("p");
        line1.textContent = "Dentour Protocol © Todos los derechos reservados";

        var line2 = document.createElement("p");
        line2.textContent = "Rialtower Productions";

        footer.appendChild(line1);
        footer.appendChild(line2);
        document.body.appendChild(footer);
    }

    function init() {
        bindToggles();
        bindLoadingForms();
        bindGlobalLoadingOverlay();
        bindIngestModeToggle();
        bindSessionControls();
        ensureGlobalFooter();
    }

    if (document.readyState === "loading") {
        document.addEventListener("DOMContentLoaded", init);
    } else {
        init();
    }

    window.addEventListener("load", function () {
        syncPlotlyTheme(document.documentElement.getAttribute("data-theme") || readStoredTheme());
    });
})();
