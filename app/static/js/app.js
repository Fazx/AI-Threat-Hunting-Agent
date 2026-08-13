/**
 * THagent - Frontend Application Logic
 */

// ---- Project Detail Page ----

var pollTimer = null;
var currentStatus = '';
var stepDetailCache = {};

if (typeof PROJECT_ID !== 'undefined') {
    currentStatus = INITIAL_STATUS;

    // Start polling if project is running
    if (currentStatus === 'running' || currentStatus === 'created' || currentStatus === 'waiting_approval') {
        startPolling();
    }

    // Load report if completed
    if (currentStatus === 'completed') {
        loadReport();
        loadSPLData();
        loadIOCData();
        loadSourcesData();
    }

    // Load SPL data if waiting for approval
    if (currentStatus === 'waiting_approval') {
        loadSPLData();
    }

    function startPolling() {
        if (pollTimer) return;  // Already polling, don't create duplicate interval
        pollTimer = setInterval(pollStatus, 2000);
    }

    function stopPolling() {
        if (pollTimer) {
            clearInterval(pollTimer);
            pollTimer = null;
        }
    }

    function pollStatus() {
        fetch(`/api/project/${PROJECT_ID}/status`)
            .then(r => r.json())
            .then(data => {
                updateTimeline(data.steps);
                updateProjectStatus(data.status, data.error_message);

                if (data.status !== 'running' && data.status !== 'created' && data.status !== 'waiting_approval') {
                    stopPolling();
                    currentStatus = data.status;
                    if (data.status === 'completed') {
                        loadReport();
                        loadSPLData();
                        loadIOCData();
                        loadSourcesData();
                    }
                }
                if (data.status === 'waiting_approval') {
                    loadSPLData();
                }
            })
            .catch(err => {
                console.error('Polling error:', err);
            });
    }

    function updateProjectStatus(status, errorMsg) {
        const el = document.getElementById('project-status');
        if (!el) return;

        const labels = {
            created: t('status.created'),
            running: '<span class="pulse"></span>' + t('status.running'),
            waiting_approval: t('status.waiting_approval'),
            stopped: t('status.stopped'),
            completed: t('status.completed'),
            failed: t('status.failed')
        };

        el.className = `status-badge status-${status}`;
        el.innerHTML = labels[status] || status;

        if (errorMsg) {
            let banner = document.querySelector('.error-banner');
            if (!banner) {
                banner = document.createElement('div');
                banner.className = 'error-banner';
                el.closest('.detail-header').querySelector('.detail-header-left').appendChild(banner);
            }
            banner.textContent = errorMsg;
        }
    }

    function updateTimeline(steps) {
        const timeline = document.getElementById('timeline');
        if (!timeline) return;

        // Remove waiting placeholder
        const waiting = timeline.querySelector('[data-status="waiting"]');
        if (waiting) waiting.remove();

        steps.forEach(step => {
            let item = timeline.querySelector(`[data-step-id="${step.id}"]`);

            if (!item) {
                // Create new timeline item
                item = document.createElement('div');
                item.className = 'timeline-item';
                item.dataset.stepId = step.id;
                item.dataset.status = step.status;
                item.innerHTML = `
                    <div class="timeline-marker status-${step.status}">
                        <span>${step.icon}</span>
                    </div>
                    <div class="timeline-content">
                        <div class="timeline-header" onclick="toggleStepDetail(${step.id})">
                            <span class="timeline-step-name">${step.display_name}</span>
                            <span class="status-tag status-${step.status}"></span>
                            <span class="timeline-detail"></span>
                            <span class="timeline-toggle">▼</span>
                        </div>
                        <div class="timeline-detail-panel" id="step-panel-${step.id}" style="display:none;">
                            <div class="panel-loading">${t('js.loading')}</div>
                        </div>
                    </div>
                `;
                timeline.appendChild(item);
            }

            // Update status
            item.dataset.status = step.status;
            const marker = item.querySelector('.timeline-marker');
            marker.className = `timeline-marker status-${step.status}`;

            const statusTag = item.querySelector('.status-tag');
            statusTag.className = `status-tag status-${step.status}`;
            const statusLabels = {
                running: '<span class="spinner"></span>' + t('step_status.running'),
                success: t('step_status.success'),
                failed: t('step_status.failed'),
                skipped: t('step_status.skipped')
            };
            statusTag.innerHTML = statusLabels[step.status] || '';

            const detail = item.querySelector('.timeline-detail');
            if (detail && step.detail) {
                detail.textContent = step.detail;
            }
        });
    }

    // Load report
    function loadReport() {
        fetch(`/api/project/${PROJECT_ID}/report`)
            .then(r => r.json())
            .then(data => {
                const el = document.getElementById('report-content');
                if (!el) return;
                if (data.exists && data.content) {
                    el.innerHTML = `<div class="markdown-body">${renderMarkdown(data.content)}</div>`;
                }
            });
    }

    // Load SPL data
    function loadSPLData() {
        fetch(`/api/project/${PROJECT_ID}/spl`)
            .then(r => r.json())
            .then(data => {
                const section = document.getElementById('spl-section');
                const list = document.getElementById('spl-list');
                if (!section || !list) return;

                if (data.queries.length > 0) {
                    section.style.display = '';
                    list.innerHTML = '';
                    data.queries.forEach(q => {
                        const statusLabels = {
                            pending: t('spl.status.pending'),
                            approved: t('spl.status.approved'),
                            rejected: t('spl.status.rejected'),
                            completed: `${t('spl.status.completed')} (${q.result_count} ${t('spl.results_count')})`,
                            failed: t('spl.status.failed'),
                            skipped: t('spl.status.skipped')
                        };

                        const item = document.createElement('div');
                        item.className = 'spl-item';
                        item.dataset.splId = q.id;

                        let checkboxHtml = '';
                        if (data.spl_mode === 'manual' && q.status === 'pending') {
                            checkboxHtml = `<input type="checkbox" class="spl-checkbox" data-spl-id="${q.id}" checked>`;
                        }

                        let resultsHtml = '';
                        if (q.result_count > 0) {
                            resultsHtml = `<div class="spl-results"><span class="results-count">📊 ${q.result_count} ${t('spl.results_count')}</span></div>`;
                        }

                        let errorHtml = '';
                        if (q.error_message) {
                            errorHtml = `<div class="spl-error">${escapeHtml(q.error_message)}</div>`;
                        }

                        item.innerHTML = `
                            <div class="spl-item-header">
                                ${checkboxHtml}
                                <span class="spl-purpose">${escapeHtml(q.purpose)}</span>
                                <span class="status-tag status-${q.status}">${statusLabels[q.status] || q.status}</span>
                            </div>
                            <div class="spl-code"><pre><code>${escapeHtml(q.spl)}</code></pre></div>
                            <div class="spl-meta">
                                ${q.data_source ? `<span>${t('spl.data_source')}: ${escapeHtml(q.data_source)}</span>` : ''}
                                ${q.risk_note ? `<span>⚠️ ${escapeHtml(q.risk_note)}</span>` : ''}
                            </div>
                            ${resultsHtml}
                            ${errorHtml}
                        `;
                        list.appendChild(item);
                    });

                    // Show controls if manual mode and there are pending queries
                    const controls = document.getElementById('spl-controls');
                    if (controls && data.spl_mode === 'manual') {
                        const hasPending = data.queries.some(q => q.status === 'pending');
                        controls.style.display = hasPending ? '' : 'none';
                    }
                }
            });
    }

    // Load IOC data
    function loadIOCData() {
        fetch(`/api/project/${PROJECT_ID}/iocs`)
            .then(r => r.json())
            .then(data => {
                const section = document.getElementById('ioc-section');
                const tbody = document.querySelector('#ioc-table tbody');
                if (!section || !tbody) return;

                if (data.iocs.length > 0) {
                    section.style.display = '';
                    tbody.innerHTML = '';
                    data.iocs.forEach(ioc => {
                        const tr = document.createElement('tr');
                        tr.innerHTML = `
                            <td><span class="ioc-type-tag">${escapeHtml(ioc.type_display)}</span></td>
                            <td><code class="ioc-value">${escapeHtml(ioc.value)}</code></td>
                            <td><span class="confidence-tag confidence-${ioc.confidence}">${ioc.confidence}</span></td>
                            <td>${escapeHtml(ioc.description)}</td>
                        `;
                        tbody.appendChild(tr);
                    });
                }
            });
    }

    // Load sources data
    function loadSourcesData() {
        fetch(`/api/project/${PROJECT_ID}/sources`)
            .then(r => r.json())
            .then(data => {
                const section = document.getElementById('sources-section');
                const list = document.getElementById('source-list');
                if (!section || !list) return;

                if (data.sources.length > 0) {
                    section.style.display = '';
                    list.innerHTML = '';
                    data.sources.forEach(src => {
                        const item = document.createElement('div');
                        item.className = 'source-item';
                        item.innerHTML = `
                            <div class="source-title">
                                ${src.url ? `<a href="${escapeHtml(src.url)}" target="_blank" rel="noopener">${escapeHtml(src.title || t('sources.unnamed'))}</a>` : escapeHtml(src.title || t('sources.unnamed'))}
                            </div>
                            <div class="source-summary">${escapeHtml(src.summary)}</div>
                            <div class="source-meta">
                                <span class="source-type-tag">${escapeHtml(src.source_type)}</span>
                                ${src.url ? `<span class="source-url">${escapeHtml(src.url)}</span>` : ''}
                            </div>
                        `;
                        list.appendChild(item);
                    });
                }
            });
    }
}

// ---- Global Functions ----

function toggleStepDetail(stepId) {
    const panel = document.getElementById(`step-panel-${stepId}`);
    if (!panel) return;

    if (panel.style.display === 'none') {
        panel.style.display = '';

        // Load detail if not cached
        if (typeof stepDetailCache !== 'undefined' && !stepDetailCache[stepId]) {
            fetch(`/api/project/${PROJECT_ID}/steps/${stepId}/detail`)
                .then(r => r.json())
                .then(data => {
                    stepDetailCache[stepId] = data;
                    renderStepPanel(panel, data);
                });
        } else if (typeof stepDetailCache !== 'undefined') {
            renderStepPanel(panel, stepDetailCache[stepId]);
        }
    } else {
        panel.style.display = 'none';
    }
}

function renderStepPanel(panel, data) {
    let html = '';

    // -- Prompts (what was sent to LLM) --
    const prompts = data.input_data && data.input_data.prompts;
    if (prompts && prompts.length > 0) {
        html += `<div class="panel-section">
            <div class="panel-section-title" onclick="togglePanelSection(this)">${t('js.panel.prompts')} <span class="panel-toggle-icon">▶</span></div>
            <div class="panel-collapsible" style="display:none">`;
        prompts.forEach(function(m) {
            html += `<div class="prompt-block"><div class="prompt-role">${escapeHtml(m.role)}</div><div class="prompt-text">${escapeHtml(m.content)}</div></div>`;
        });
        html += `</div></div>`;
    }

    // -- Reasoning / Thinking --
    const reasoning = data.output_data && data.output_data.reasoning;
    if (reasoning) {
        html += `<div class="panel-section">
            <div class="panel-section-title" onclick="togglePanelSection(this)">${t('js.panel.reasoning')} <span class="panel-toggle-icon">▶</span></div>
            <div class="panel-collapsible" style="display:none"><div class="thinking-block">${escapeHtml(reasoning)}</div></div>
        </div>`;
    }

    // -- Token usage --
    const usage = data.output_data && data.output_data.usage;
    if (usage && usage.total_tokens > 0) {
        html += `<div class="token-usage">📊 Token: ${usage.prompt_tokens || 0} prompt + ${usage.completion_tokens || 0} completion = ${usage.total_tokens} total</div>`;
    }

    // -- Original input (without prompts) --
    const inputClean = Object.assign({}, data.input_data || {});
    delete inputClean.prompts;
    if (Object.keys(inputClean).length > 0) {
        html += `<div class="panel-section"><div class="panel-section-title">${t('js.panel.input')}</div><div class="panel-json">${escapeHtml(JSON.stringify(inputClean, null, 2))}</div></div>`;
    }

    // -- Output (without reasoning/usage) --
    const outputClean = Object.assign({}, data.output_data || {});
    delete outputClean.reasoning;
    delete outputClean.usage;
    if (Object.keys(outputClean).length > 0) {
        html += `<div class="panel-section"><div class="panel-section-title">${t('js.panel.output')}</div><div class="panel-json">${escapeHtml(JSON.stringify(outputClean, null, 2))}</div></div>`;
    }

    // -- Detail --
    if (data.detail) {
        html += `<div class="panel-section"><div class="panel-section-title">${t('js.panel.detail')}</div><p>${escapeHtml(data.detail)}</p></div>`;
    }

    panel.innerHTML = html;
}

function togglePanelSection(titleEl) {
    var content = titleEl.nextElementSibling;
    var icon = titleEl.querySelector('.panel-toggle-icon');
    if (content.style.display === 'none') {
        content.style.display = '';
        if (icon) icon.textContent = '▼';
    } else {
        content.style.display = 'none';
        if (icon) icon.textContent = '▶';
    }
}

function approveSelectedSPL() {
    const checkboxes = document.querySelectorAll('.spl-checkbox:checked');
    const approvedIds = Array.from(checkboxes).map(cb => parseInt(cb.dataset.splId));

    if (approvedIds.length === 0) {
        alert(t('js.spl.alert_no_select'));
        return;
    }

    fetch(`/api/project/${PROJECT_ID}/spl/approve`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ approved_ids: approvedIds }),
    })
        .then(r => r.json())
        .then(data => {
            if (data.success) {
                // Hide controls and restart polling
                const controls = document.getElementById('spl-controls');
                if (controls) controls.style.display = 'none';
                startPolling();
                // Reload SPL after delay
                setTimeout(loadSPLData, 1000);
            } else {
                alert(data.error || t('js.spl.op_failed'));
            }
        });
}

function selectAllSPL(checked) {
    document.querySelectorAll('.spl-checkbox').forEach(cb => {
        cb.checked = checked;
    });
}

function stopProject() {
    if (!confirm(t('js.stop_confirm'))) return;
    fetch(`/api/project/${PROJECT_ID}/stop`, { method: 'POST' })
        .then(r => r.json())
        .then(data => {
            if (data.success) {
                startPolling();
            } else {
                alert(data.error || t('js.spl.op_failed'));
            }
        });
}

function restartProject() {
    if (!confirm(t('js.restart_confirm'))) return;
    fetch(`/api/project/${PROJECT_ID}/restart`, { method: 'POST' })
        .then(r => r.json())
        .then(data => {
            if (data.success) {
                location.reload();
            } else {
                alert(data.error || t('js.spl.op_failed'));
            }
        });
}

// ---- Simple Markdown Renderer ----

function renderMarkdown(text) {
    if (!text) return '';

    let html = escapeHtml(text);

    // Headers
    html = html.replace(/^### (.+)$/gm, '<h3>$1</h3>');
    html = html.replace(/^## (.+)$/gm, '<h2>$1</h2>');
    html = html.replace(/^# (.+)$/gm, '<h1>$1</h1>');

    // Bold
    html = html.replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>');

    // Italic
    html = html.replace(/\*(.+?)\*/g, '<em>$1</em>');

    // Code blocks
    html = html.replace(/```(\w*)\n([\s\S]*?)```/g, '<pre><code>$2</code></pre>');

    // Inline code
    html = html.replace(/`(.+?)`/g, '<code>$1</code>');

    // Links
    html = html.replace(/\[(.+?)\]\((.+?)\)/g, '<a href="$2" target="_blank" rel="noopener">$1</a>');

    // Lists
    html = html.replace(/^- (.+)$/gm, '<li>$1</li>');
    html = html.replace(/(<li>.*<\/li>\n?)+/g, '<ul>$&</ul>');

    // Numbered lists
    html = html.replace(/^\d+\. (.+)$/gm, '<li>$1</li>');

    // Blockquotes
    html = html.replace(/^> (.+)$/gm, '<blockquote>$1</blockquote>');

    // Horizontal rules
    html = html.replace(/^---$/gm, '<hr>');

    // Paragraphs (double newlines)
    html = html.replace(/\n\n/g, '</p><p>');
    html = '<p>' + html + '</p>';

    // Clean up
    html = html.replace(/<p><h/g, '<h');
    html = html.replace(/<\/h(\d)><\/p>/g, '</h$1>');
    html = html.replace(/<p><ul>/g, '<ul>');
    html = html.replace(/<\/ul><\/p>/g, '</ul>');
    html = html.replace(/<p><pre>/g, '<pre>');
    html = html.replace(/<\/pre><\/p>/g, '</pre>');
    html = html.replace(/<p><blockquote>/g, '<blockquote>');
    html = html.replace(/<\/blockquote><\/p>/g, '</blockquote>');
    html = html.replace(/<p><hr><\/p>/g, '<hr>');
    html = html.replace(/<p>\s*<\/p>/g, '');

    return html;
}

function escapeHtml(text) {
    if (!text) return '';
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

// ---- Auto-dismiss flash messages ----
document.querySelectorAll('.flash').forEach(flash => {
    setTimeout(() => {
        flash.style.opacity = '0';
        flash.style.transform = 'translateY(-10px)';
        flash.style.transition = '0.3s ease';
        setTimeout(() => flash.remove(), 300);
    }, 5000);
});
