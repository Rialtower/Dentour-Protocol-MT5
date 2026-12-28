(function () {
    "use strict";

    var STORAGE_KEY = "dentour-theme";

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
                if (summary && s && e) {
                    summary.textContent = "· " + s + "–" + e + " (Hora Colombia)";
                }
            });
        }
    }

    function init() {
        bindToggles();
        bindLoadingForms();
        bindIngestModeToggle();
        bindSessionControls();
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
