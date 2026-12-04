(function () {
    "use strict";

    const BLOCK_LABELS = {
        TEXTO: "Texto",
        IMAGEN: "Imagen",
        VIDEO: "Video",
        AUDIO: "Audio",
        DOCUMENTO: "Documento",
        ENLACE: "Enlace",
        DOS_COLUMNAS: "Dos columnas",
    };

    const ACCEPT_BY_TYPE = {
        IMAGEN: ".jpg,.jpeg,.png,.gif,.webp",
        VIDEO: ".mp4,.webm",
        AUDIO: ".mp3,.wav",
        DOCUMENTO: ".pdf,.doc,.docx,.ppt,.pptx,.xls,.xlsx,.txt",
        DOS_COLUMNAS: ".pdf,.jpg,.jpeg,.png,.gif,.webp,.mp4,.webm,.mp3,.wav,.doc,.docx,.ppt,.pptx,.xls,.xlsx,.txt",
    };

    function escapeHtml(text) {
        return String(text || "")
            .replaceAll("&", "&amp;")
            .replaceAll("<", "&lt;")
            .replaceAll(">", "&gt;")
            .replaceAll('"', "&quot;")
            .replaceAll("'", "&#039;");
    }

    function detectVideoEmbed(url) {
        if (!url) return null;
        try {
            const parsed = new URL(url.trim());
            if (parsed.protocol !== "http:" && parsed.protocol !== "https:") return null;
            const host = parsed.hostname.toLowerCase();
            const path = parsed.pathname.replace(/^\/+|\/+$/g, "");

            if (["youtube.com", "www.youtube.com", "m.youtube.com", "youtube-nocookie.com", "www.youtube-nocookie.com"].includes(host)) {
                let id = null;
                if (path === "watch") id = parsed.searchParams.get("v");
                else if (path.startsWith("embed/")) id = path.split("/")[1];
                else if (path.startsWith("shorts/")) id = path.split("/")[1];
                if (id && /^[A-Za-z0-9_-]{6,20}$/.test(id)) {
                    return { provider: "YouTube", embedUrl: `https://www.youtube.com/embed/${id}` };
                }
            }

            if (host === "youtu.be" || host === "www.youtu.be") {
                const id = path.split("/")[0];
                if (id && /^[A-Za-z0-9_-]{6,20}$/.test(id)) {
                    return { provider: "YouTube", embedUrl: `https://www.youtube.com/embed/${id}` };
                }
            }

            if (["vimeo.com", "www.vimeo.com", "player.vimeo.com"].includes(host)) {
                const parts = path.split("/").filter(Boolean);
                const id = host === "player.vimeo.com" && parts[0] === "video" ? parts[1] : parts[parts.length - 1];
                if (id && /^\d{5,20}$/.test(id)) {
                    return { provider: "Vimeo", embedUrl: `https://player.vimeo.com/video/${id}` };
                }
            }
        } catch (_) {
            return null;
        }
        return null;
    }

    function initBloquesBuilder() {
        const container = document.getElementById("blocksContainer");
        const payloadInput = document.getElementById("bloquesPayload");
        const emptyHint = document.getElementById("blocksEmptyHint");
        if (!container || !payloadInput) return;

        let existingResources = [];
        const resourcesEl = document.getElementById("existingResourcesData");
        if (resourcesEl) {
            try {
                existingResources = JSON.parse(resourcesEl.textContent || "[]");
            } catch (_) {
                existingResources = [];
            }
        }

        let initialBlocks = [];
        const initialEl = document.getElementById("initialBlocksData");
        if (initialEl) {
            try {
                initialBlocks = JSON.parse(initialEl.textContent || "[]");
            } catch (_) {
                initialBlocks = [];
            }
        }

        let uidCounter = 0;

        function buildResourceSelect(selectedId, filterType) {
            if (!existingResources.length) return "";
            const filtered = filterType
                ? existingResources.filter((r) => {
                      if (filterType === "DOCUMENTO") {
                          return ["PDF", "DOCUMENTO", "PRESENTACION"].includes(r.tipo);
                      }
                      return r.tipo === filterType;
                  })
                : existingResources;

            if (!filtered.length) return "";

            const options = filtered
                .map((r) => {
                    const sel = String(selectedId || "") === String(r.id) ? "selected" : "";
                    return `<option value="${r.id}" ${sel}>${escapeHtml(r.tipo)} - ${escapeHtml(r.nombre_original)}</option>`;
                })
                .join("");

            return `
                <div class="mb-2">
                    <label class="form-label fw-bold">Usar recurso ya cargado</label>
                    <select class="form-select block-recurso-select">
                        <option value="">-- Ninguno / subir nuevo --</option>
                        ${options}
                    </select>
                </div>
            `;
        }

        function refreshOrderBadges() {
            const cards = container.querySelectorAll(".block-item");
            if (emptyHint) {
                emptyHint.hidden = cards.length > 0;
            }
            cards.forEach((card, index) => {
                const badge = card.querySelector(".block-order-badge");
                if (badge) {
                    const tipo = card.dataset.blockType;
                    badge.textContent = `#${index + 1} · ${BLOCK_LABELS[tipo] || tipo}`;
                }
            });
        }

        function updateEmbedStatus(card) {
            const urlInput = card.querySelector(".block-url-input");
            const statusEl = card.querySelector(".block-embed-status");
            if (!urlInput || !statusEl) return;

            const embed = detectVideoEmbed(urlInput.value);
            if (embed) {
                statusEl.innerHTML = `<span class="badge text-bg-success"><i class="bi bi-check-circle me-1"></i>Embed ${embed.provider} detectado</span>`;
            } else if (urlInput.value.trim()) {
                statusEl.innerHTML = `<span class="text-muted small">Se mostrará como enlace externo.</span>`;
            } else {
                statusEl.innerHTML = "";
            }
        }

        function createBlockCard(blockData) {
            const tipo = (blockData.tipo || "TEXTO").toUpperCase();
            const uid = `bloque_file_${++uidCounter}`;
            const titulo = blockData.titulo || "";
            const contenido = blockData.contenido_html || "";
            const recursoId = blockData.recurso_id || "";
            const urlExterna = blockData.url_externa || "";
            const config = blockData.config_json || {};

            const card = document.createElement("div");
            card.className = "resource-row block-item";
            card.dataset.blockType = tipo;
            card.dataset.fileField = uid;

            let bodyHtml = "";

            if (tipo === "TEXTO") {
                bodyHtml = `
                    <div>
                        <label class="form-label fw-bold">Contenido del bloque</label>
                        <textarea class="form-control block-content-input" rows="4" placeholder="Escribe el contenido explicativo del bloque...">${escapeHtml(contenido)}</textarea>
                    </div>
                `;
            } else if (tipo === "IMAGEN" || tipo === "AUDIO" || tipo === "DOCUMENTO") {
                const accept = ACCEPT_BY_TYPE[tipo] || "";
                bodyHtml = `
                    ${buildResourceSelect(recursoId, tipo)}
                    <div class="mb-2">
                        <label class="form-label fw-bold">Subir archivo (${BLOCK_LABELS[tipo]})</label>
                        <input class="form-control block-file-input" type="file" name="${uid}" accept="${accept}">
                    </div>
                    <div>
                        <label class="form-label fw-bold">Descripción o pie opcional</label>
                        <textarea class="form-control block-content-input" rows="2" placeholder="Nota o explicación breve...">${escapeHtml(contenido)}</textarea>
                    </div>
                `;
            } else if (tipo === "VIDEO") {
                bodyHtml = `
                    <div class="row g-2">
                        <div class="col-md-6">
                            ${buildResourceSelect(recursoId, "VIDEO")}
                            <label class="form-label fw-bold">Subir video local (MP4/WEBM)</label>
                            <input class="form-control block-file-input" type="file" name="${uid}" accept="${ACCEPT_BY_TYPE.VIDEO}">
                        </div>
                        <div class="col-md-6">
                            <label class="form-label fw-bold">O enlace YouTube / Vimeo</label>
                            <input class="form-control block-url-input" type="url" maxlength="500" value="${escapeHtml(urlExterna)}" placeholder="https://www.youtube.com/watch?v=...">
                            <div class="block-embed-status mt-1"></div>
                        </div>
                        <div class="col-12">
                            <label class="form-label fw-bold">Descripción opcional</label>
                            <textarea class="form-control block-content-input" rows="2" placeholder="Contexto o guía para ver el video...">${escapeHtml(contenido)}</textarea>
                        </div>
                    </div>
                `;
            } else if (tipo === "ENLACE") {
                bodyHtml = `
                    <div class="mb-2">
                        <label class="form-label fw-bold">URL externa</label>
                        <input class="form-control block-url-input" type="url" maxlength="500" value="${escapeHtml(urlExterna)}" placeholder="https://ejemplo.com/recurso">
                    </div>
                    <div>
                        <label class="form-label fw-bold">Descripción opcional</label>
                        <textarea class="form-control block-content-input" rows="2" placeholder="¿Qué encontrará el alumno en este enlace?">${escapeHtml(contenido)}</textarea>
                    </div>
                `;
            } else if (tipo === "DOS_COLUMNAS") {
                const lado = config.lado_recurso === "izquierda" ? "izquierda" : "derecha";
                bodyHtml = `
                    <div class="row g-3">
                        <div class="col-md-6">
                            <label class="form-label fw-bold">Columna de texto</label>
                            <textarea class="form-control block-content-input" rows="5" placeholder="Texto explicativo de esta columna...">${escapeHtml(contenido)}</textarea>
                        </div>
                        <div class="col-md-6">
                            ${buildResourceSelect(recursoId, null)}
                            <div class="mb-2">
                                <label class="form-label fw-bold">Subir archivo multimedia</label>
                                <input class="form-control block-file-input" type="file" name="${uid}" accept="${ACCEPT_BY_TYPE.DOS_COLUMNAS}">
                            </div>
                            <div class="mb-2">
                                <label class="form-label fw-bold">O URL externa (YouTube, Vimeo o enlace)</label>
                                <input class="form-control block-url-input" type="url" maxlength="500" value="${escapeHtml(urlExterna)}" placeholder="https://...">
                                <div class="block-embed-status mt-1"></div>
                            </div>
                            <div>
                                <label class="form-label fw-bold">Posición del recurso</label>
                                <select class="form-select block-config-lado">
                                    <option value="derecha" ${lado === "derecha" ? "selected" : ""}>Derecha (Texto | Recurso)</option>
                                    <option value="izquierda" ${lado === "izquierda" ? "selected" : ""}>Izquierda (Recurso | Texto)</option>
                                </select>
                            </div>
                        </div>
                    </div>
                `;
            }

            card.innerHTML = `
                <div class="d-flex justify-content-between align-items-center flex-wrap gap-2 mb-3">
                    <span class="badge text-bg-primary block-order-badge"></span>
                    <div class="d-flex gap-1">
                        <button type="button" class="btn btn-sm btn-outline-secondary rounded-pill move-block-up" title="Subir bloque">
                            <i class="bi bi-arrow-up"></i>
                        </button>
                        <button type="button" class="btn btn-sm btn-outline-secondary rounded-pill move-block-down" title="Bajar bloque">
                            <i class="bi bi-arrow-down"></i>
                        </button>
                        <button type="button" class="btn btn-sm btn-outline-danger rounded-pill remove-block" title="Eliminar bloque">
                            <i class="bi bi-trash"></i>
                        </button>
                    </div>
                </div>
                <div class="mb-2">
                    <label class="form-label fw-bold">Título del bloque (opcional)</label>
                    <input class="form-control block-title-input" type="text" maxlength="200" value="${escapeHtml(titulo)}" placeholder="Ej. Video introductorio o Ejemplo práctico">
                </div>
                ${bodyHtml}
            `;

            card.querySelector(".move-block-up").addEventListener("click", function () {
                const prev = card.previousElementSibling;
                if (prev) {
                    container.insertBefore(card, prev);
                    refreshOrderBadges();
                }
            });

            card.querySelector(".move-block-down").addEventListener("click", function () {
                const next = card.nextElementSibling;
                if (next) {
                    container.insertBefore(next, card);
                    refreshOrderBadges();
                }
            });

            card.querySelector(".remove-block").addEventListener("click", function () {
                card.remove();
                refreshOrderBadges();
            });

            const urlInput = card.querySelector(".block-url-input");
            if (urlInput) {
                urlInput.addEventListener("input", function () {
                    updateEmbedStatus(card);
                });
                updateEmbedStatus(card);
            }

            container.appendChild(card);
            refreshOrderBadges();
        }

        function serialize() {
            const blocks = [];
            container.querySelectorAll(".block-item").forEach((card, index) => {
                const tipo = card.dataset.blockType;
                const titulo = (card.querySelector(".block-title-input")?.value || "").trim();
                const contenido_html = (card.querySelector(".block-content-input")?.value || "").trim();
                const recursoVal = card.querySelector(".block-recurso-select")?.value || "";
                const recurso_id = recursoVal && /^\d+$/.test(recursoVal) ? Number(recursoVal) : null;
                const url_externa = (card.querySelector(".block-url-input")?.value || "").trim();
                const fileInput = card.querySelector(".block-file-input");
                const hasFile = fileInput && fileInput.files && fileInput.files.length > 0;

                const config_json = {};
                const ladoSelect = card.querySelector(".block-config-lado");
                if (ladoSelect) {
                    config_json.lado_recurso = ladoSelect.value;
                }

                blocks.push({
                    tipo,
                    orden: index + 1,
                    titulo,
                    contenido_html,
                    recurso_id,
                    file_field: hasFile ? card.dataset.fileField : null,
                    url_externa,
                    config_json,
                });
            });

            payloadInput.value = JSON.stringify(blocks);
            return blocks;
        }

        function validate(allowedExtensions) {
            const blocks = serialize();
            for (const block of blocks) {
                if (block.url_externa && !/^https?:\/\//i.test(block.url_externa)) {
                    return "Las URLs de los bloques deben comenzar con http:// o https://.";
                }
            }

            if (Array.isArray(allowedExtensions) && allowedExtensions.length > 0) {
                const fileInputs = container.querySelectorAll(".block-file-input");
                for (const input of fileInputs) {
                    for (const file of Array.from(input.files || [])) {
                        const ext = file.name.includes(".") ? file.name.split(".").pop().toLowerCase() : "";
                        if (!allowedExtensions.includes(ext)) {
                            return `El archivo "${file.name}" en los bloques tiene una extensión no permitida.`;
                        }
                    }
                }
            }

            return null;
        }

        function getPreviewHtml() {
            const blocks = serialize();
            if (!blocks.length) return "";

            let html = `<div class="preview-section"><h5>Bloques de contenido multimedia</h5>`;
            blocks.forEach((b, idx) => {
                const title = b.titulo ? escapeHtml(b.titulo) : `Bloque ${idx + 1} (${BLOCK_LABELS[b.tipo] || b.tipo})`;
                html += `<div class="mb-3"><strong>${title}</strong>`;
                if (b.contenido_html) {
                    html += `<div>${b.contenido_html}</div>`;
                }
                if (b.url_externa) {
                    const embed = detectVideoEmbed(b.url_externa);
                    if (embed) {
                        html += `<div class="small text-muted">Video embebido (${embed.provider}): ${escapeHtml(b.url_externa)}</div>`;
                    } else {
                        html += `<div><a href="${escapeHtml(b.url_externa)}" target="_blank" rel="noopener">${escapeHtml(b.url_externa)}</a></div>`;
                    }
                }
                if (b.file_field) {
                    html += `<div class="small text-muted">Archivo nuevo adjunto en este bloque.</div>`;
                } else if (b.recurso_id) {
                    html += `<div class="small text-muted">Recurso existente #${b.recurso_id} vinculado.</div>`;
                }
                html += `</div>`;
            });
            html += `</div>`;
            return html;
        }

        document.querySelectorAll("[data-add-block]").forEach((btn) => {
            btn.addEventListener("click", function () {
                createBlockCard({ tipo: this.dataset.addBlock });
            });
        });

        initialBlocks.forEach((item) => createBlockCard(item));
        refreshOrderBadges();

        window.BloquesBuilder = {
            serialize,
            validate,
            getPreviewHtml,
        };
    }

    if (document.readyState === "loading") {
        document.addEventListener("DOMContentLoaded", initBloquesBuilder);
    } else {
        initBloquesBuilder();
    }
})();
