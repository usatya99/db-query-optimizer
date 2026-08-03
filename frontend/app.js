// API Configuration
const API_BASE = window.location.origin;

// DOM Elements
const queryInput = document.getElementById('queryInput');
const analyzeBtn = document.getElementById('analyzeBtn');
const formatBtn = document.getElementById('formatBtn');
const clearBtn = document.getElementById('clearBtn');
const explainBtn = document.getElementById('explainBtn');
const loadingState = document.getElementById('loadingState');
const resultsSection = document.getElementById('resultsSection');
const errorDisplay = document.getElementById('errorDisplay');
const healthStatus = document.getElementById('healthStatus');

// State
let currentAnalysis = null;

// Initialize
document.addEventListener('DOMContentLoaded', () => {
    checkHealth();
    setupEventListeners();
    loadExampleQueries();
});

// Event Listeners
function setupEventListeners() {
    analyzeBtn.addEventListener('click', analyzeQuery);
    formatBtn.addEventListener('click', formatQuery);
    clearBtn.addEventListener('click', clearQuery);
    explainBtn.addEventListener('click', runExplain);

    // Enter key to analyze (Ctrl+Enter)
    queryInput.addEventListener('keydown', (e) => {
        if (e.ctrlKey && e.key === 'Enter') {
            analyzeQuery();
        }
    });
}

function loadExampleQueries() {
    const exampleButtons = document.querySelectorAll('.example-btn');
    exampleButtons.forEach(btn => {
        btn.addEventListener('click', () => {
            queryInput.value = btn.dataset.query;
            queryInput.focus();
        });
    });
}

// Helper function to safely escape HTML
function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

// Health Check
async function checkHealth() {
    try {
        const response = await fetch(`${API_BASE}/api/health`);
        const data = await response.json();

        healthStatus.className = data.database_connected ? 'health-status connected' : 'health-status disconnected';

        const icon = document.createElement('i');
        icon.className = 'fas fa-circle';
        const span = document.createElement('span');
        span.textContent = data.database_connected ? 'Database Connected' : 'Database Not Connected';

        healthStatus.textContent = '';
        healthStatus.appendChild(icon);
        healthStatus.appendChild(document.createTextNode(' '));
        healthStatus.appendChild(span);
    } catch (error) {
        healthStatus.className = 'health-status disconnected';

        const icon = document.createElement('i');
        icon.className = 'fas fa-circle';
        const span = document.createElement('span');
        span.textContent = 'Connection Error';

        healthStatus.textContent = '';
        healthStatus.appendChild(icon);
        healthStatus.appendChild(document.createTextNode(' '));
        healthStatus.appendChild(span);
    }
}

// Analyze Query
async function analyzeQuery() {
    const query = queryInput.value.trim();

    if (!query) {
        showError('Please enter a SQL query');
        return;
    }

    hideError();
    showLoading();
    hideResults();

    try {
        const response = await fetch(`${API_BASE}/api/analyze`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ query }),
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.error || 'Failed to analyze query');
        }

        if (!data.success) {
            throw new Error(data.error || 'Analysis failed');
        }

        currentAnalysis = data;
        displayResults(data);
        hideLoading();
        showResults();

    } catch (error) {
        hideLoading();
        showError(error.message);
    }
}

// Display Results
function displayResults(data) {
    // Query Info
    document.getElementById('queryType').textContent = data.query_type || 'Unknown';
    document.getElementById('queryTables').textContent = data.tables.length > 0
        ? data.tables.join(', ')
        : 'None detected';

    const complexity = data.complexity_score || 0;
    document.getElementById('complexityScore').textContent = complexity;
    document.getElementById('suggestionCount').textContent = data.suggestions.length;

    // Complexity bar
    const complexityBar = document.getElementById('complexityBarFill');
    complexityBar.style.width = `${complexity}%`;

    // Show mode indicator
    const mode = data.mode || 'sample';
    const modeIndicator = document.createElement('div');
    modeIndicator.className = `mode-indicator mode-${mode}`;
    modeIndicator.innerHTML = mode === 'explain_analyze'
        ? '<i class="fas fa-database"></i> EXPLAIN ANALYZE Mode - Comprehensive Analysis'
        : '<i class="fas fa-file-code"></i> Sample Query Mode - Static Analysis';

    // Insert mode indicator before suggestions if not already present
    const suggestionsSection = document.querySelector('.suggestions-section');
    const existingIndicator = document.querySelector('.mode-indicator');
    if (existingIndicator) {
        existingIndicator.remove();
    }
    suggestionsSection.parentNode.insertBefore(modeIndicator, suggestionsSection);

    // Suggestions
    displaySuggestions(data.suggestions);

    // Formatted Query
    document.getElementById('formattedQuery').textContent = data.formatted_query;

    // Optimized Query
    document.getElementById('optimizedQuery').textContent = data.optimized_query || data.formatted_query;

    // Table stats (if available from DB connection)
    displayTableStats(data.table_stats);

    // If EXPLAIN ANALYZE mode, automatically display EXPLAIN results
    if (mode === 'explain_analyze' && data.explain_data) {
        displayExplainResults(data.explain_data);
    }
}

function displayTableStats(tableStats) {
    const statsContainer = document.getElementById('tableStatsContainer');
    if (!statsContainer) return;

    if (!tableStats || Object.keys(tableStats).length === 0) {
        statsContainer.style.display = 'none';
        return;
    }

    statsContainer.style.display = 'block';
    const statsContent = document.getElementById('tableStatsContent');
    statsContent.textContent = '';

    Object.entries(tableStats).forEach(([tableName, stats]) => {
        const tableCard = document.createElement('div');
        tableCard.className = 'table-stat-card';

        const header = document.createElement('h4');
        header.textContent = tableName;
        tableCard.appendChild(header);

        const grid = document.createElement('div');
        grid.className = 'stat-grid';

        const items = [
            { label: 'Rows', value: stats.row_count?.toLocaleString() || '-' },
            { label: 'Table Size', value: stats.table_size || '-' },
            { label: 'Indexes Size', value: stats.indexes_size || '-' },
            { label: 'Total Size', value: stats.total_size || '-' }
        ];

        items.forEach(item => {
            const statItem = document.createElement('div');
            statItem.className = 'stat-item';

            const label = document.createElement('div');
            label.className = 'stat-label';
            label.textContent = item.label;

            const value = document.createElement('div');
            value.className = 'stat-value';
            value.textContent = item.value;

            statItem.appendChild(label);
            statItem.appendChild(value);
            grid.appendChild(statItem);
        });

        tableCard.appendChild(grid);

        if (stats.indexes && stats.indexes.length > 0) {
            const indexHeader = document.createElement('div');
            indexHeader.className = 'index-header';
            indexHeader.textContent = `Indexes (${stats.indexes.length})`;
            tableCard.appendChild(indexHeader);

            stats.indexes.forEach(idx => {
                const indexItem = document.createElement('div');
                indexItem.className = 'index-item';
                indexItem.textContent = idx.name;
                tableCard.appendChild(indexItem);
            });
        }

        statsContent.appendChild(tableCard);
    });
}

// Display Suggestions
function displaySuggestions(suggestions) {
    const suggestionsList = document.getElementById('suggestionsList');
    suggestionsList.textContent = ''; // Clear existing content

    if (suggestions.length === 0) {
        const emptyDiv = document.createElement('div');
        emptyDiv.className = 'empty-state';

        const icon = document.createElement('i');
        icon.className = 'fas fa-check-circle';

        const p = document.createElement('p');
        p.textContent = 'No optimization suggestions. Your query looks good!';

        emptyDiv.appendChild(icon);
        emptyDiv.appendChild(p);
        suggestionsList.appendChild(emptyDiv);
        return;
    }

    suggestions.forEach(suggestion => {
        const card = createSuggestionCard(suggestion);
        suggestionsList.appendChild(card);
    });
}

function createSuggestionCard(suggestion) {
    const card = document.createElement('div');
    card.className = `suggestion-card ${suggestion.severity}`;

    const impactClass = suggestion.impact ? suggestion.impact.toLowerCase() : 'low';

    // Header
    const header = document.createElement('div');
    header.className = 'suggestion-header';

    const titleDiv = document.createElement('div');
    titleDiv.className = 'suggestion-title';

    const icon = document.createElement('i');
    icon.className = `fas ${getSeverityIcon(suggestion.severity)}`;

    titleDiv.appendChild(icon);
    titleDiv.appendChild(document.createTextNode(' ' + suggestion.title));

    const badge = document.createElement('span');
    badge.className = `suggestion-badge ${impactClass}`;
    badge.textContent = `${suggestion.impact || 'Low'} Impact`;

    header.appendChild(titleDiv);
    header.appendChild(badge);

    // Description
    const description = document.createElement('div');
    description.className = 'suggestion-description';
    description.textContent = suggestion.description;

    card.appendChild(header);
    card.appendChild(description);

    // Recommendation
    if (suggestion.recommendation) {
        const recommendation = document.createElement('div');
        recommendation.className = 'suggestion-recommendation';

        const strong = document.createElement('strong');
        strong.textContent = '💡 Recommendation:';

        const br = document.createElement('br');

        recommendation.appendChild(strong);
        recommendation.appendChild(br);
        recommendation.appendChild(document.createTextNode(suggestion.recommendation));

        card.appendChild(recommendation);
    }

    return card;
}

function getSeverityIcon(severity) {
    switch (severity) {
        case 'error':
            return 'fa-times-circle';
        case 'warning':
            return 'fa-exclamation-triangle';
        case 'info':
            return 'fa-info-circle';
        default:
            return 'fa-lightbulb';
    }
}

// Run EXPLAIN
async function runExplain() {
    if (!currentAnalysis) {
        showError('Please analyze a query first');
        return;
    }

    const query = queryInput.value.trim();
    explainBtn.disabled = true;

    const spinner = document.createElement('i');
    spinner.className = 'fas fa-spinner fa-spin';
    explainBtn.textContent = ' Running EXPLAIN...';
    explainBtn.insertBefore(spinner, explainBtn.firstChild);

    try {
        const response = await fetch(`${API_BASE}/api/explain`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ query }),
        });

        const data = await response.json();

        if (!response.ok || !data.success) {
            throw new Error(data.error || 'Failed to run EXPLAIN');
        }

        displayExplainResults(data);

    } catch (error) {
        showError(error.message);
    } finally {
        explainBtn.disabled = false;
        const playIcon = document.createElement('i');
        playIcon.className = 'fas fa-play';
        explainBtn.textContent = ' Run EXPLAIN';
        explainBtn.insertBefore(playIcon, explainBtn.firstChild);
    }
}

// Display EXPLAIN Results
function displayExplainResults(data) {
    const explainResults = document.getElementById('explainResults');
    explainResults.style.display = 'block';

    // Metrics
    const metrics = data.metrics || {};
    document.getElementById('totalCost').textContent = metrics.total_cost?.toFixed(2) || '-';
    document.getElementById('startupCost').textContent = metrics.startup_cost?.toFixed(2) || '-';
    document.getElementById('estimatedRows').textContent = metrics.estimated_rows || '-';
    document.getElementById('executionTime').textContent = metrics.execution_time_ms
        ? `${metrics.execution_time_ms.toFixed(2)} ms`
        : 'N/A (use EXPLAIN ANALYZE)';

    // Cost visualization chart
    renderCostChart(data.visualization);

    // Plan Tree
    const explainTree = document.getElementById('explainTree');
    explainTree.textContent = ''; // Clear existing content

    if (data.visualization) {
        renderPlanTree(data.visualization, explainTree, 0);
    }
}

let costChart = null;

function renderCostChart(planTree) {
    if (!planTree) return;

    const ctx = document.getElementById('costChart');
    if (!ctx) return;

    // Flatten plan tree to collect all node costs
    const nodes = [];
    function collectNodes(node, depth = 0) {
        nodes.push({
            label: `${node.node_type}${node.relation ? ` (${node.relation})` : ''}`,
            cost: node.total_cost || 0,
            depth: depth
        });
        if (node.children) {
            node.children.forEach(child => collectNodes(child, depth + 1));
        }
    }
    collectNodes(planTree);

    // Destroy previous chart if exists
    if (costChart) {
        costChart.destroy();
    }

    // Create bar chart showing cost breakdown by node
    costChart = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: nodes.map(n => n.label),
            datasets: [{
                label: 'Query Cost',
                data: nodes.map(n => n.cost),
                backgroundColor: nodes.map(n => {
                    const colors = ['#4f46e5', '#7c3aed', '#db2777', '#dc2626', '#ea580c'];
                    return colors[n.depth % colors.length];
                }),
                borderColor: '#1e293b',
                borderWidth: 1
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    display: false
                },
                title: {
                    display: true,
                    text: 'Cost Breakdown by Operation',
                    color: '#f1f5f9',
                    font: { size: 14 }
                }
            },
            scales: {
                y: {
                    beginAtZero: true,
                    ticks: { color: '#cbd5e1' },
                    grid: { color: '#334155' }
                },
                x: {
                    ticks: { color: '#cbd5e1', maxRotation: 45, minRotation: 45 },
                    grid: { color: '#334155' }
                }
            }
        }
    });
}

function renderPlanTree(node, parentElement, level) {
    const nodeDiv = document.createElement('div');
    nodeDiv.className = 'plan-node';
    nodeDiv.style.marginLeft = `${level * 20}px`;

    const header = document.createElement('div');
    header.className = 'plan-node-header';
    header.textContent = `${node.node_type}${node.relation ? ` on ${node.relation}` : ''}`;

    const details = document.createElement('div');
    details.className = 'plan-node-details';

    let detailsText = `Cost: ${node.startup_cost?.toFixed(2)} .. ${node.total_cost?.toFixed(2)} | `;
    detailsText += `Rows: ${node.plan_rows} | Width: ${node.plan_width}`;

    if (node.index_name) {
        detailsText += ` | Index: ${node.index_name}`;
    }

    details.textContent = detailsText;

    if (node.filter) {
        const br = document.createElement('br');
        details.appendChild(br);
        details.appendChild(document.createTextNode(`Filter: ${node.filter}`));
    }

    nodeDiv.appendChild(header);
    nodeDiv.appendChild(details);
    parentElement.appendChild(nodeDiv);

    if (node.children && node.children.length > 0) {
        node.children.forEach(child => {
            renderPlanTree(child, parentElement, level + 1);
        });
    }
}

// Format Query
async function formatQuery() {
    const query = queryInput.value.trim();
    if (!query) return;

    // Simple client-side formatting
    const formatted = query
        .replace(/\bSELECT\b/gi, 'SELECT')
        .replace(/\bFROM\b/gi, '\nFROM')
        .replace(/\bWHERE\b/gi, '\nWHERE')
        .replace(/\bAND\b/gi, '\n  AND')
        .replace(/\bOR\b/gi, '\n  OR')
        .replace(/\bJOIN\b/gi, '\nJOIN')
        .replace(/\bLEFT JOIN\b/gi, '\nLEFT JOIN')
        .replace(/\bRIGHT JOIN\b/gi, '\nRIGHT JOIN')
        .replace(/\bINNER JOIN\b/gi, '\nINNER JOIN')
        .replace(/\bON\b/gi, '\n  ON')
        .replace(/\bGROUP BY\b/gi, '\nGROUP BY')
        .replace(/\bORDER BY\b/gi, '\nORDER BY')
        .replace(/\bLIMIT\b/gi, '\nLIMIT');

    queryInput.value = formatted;
}

// Clear Query
function clearQuery() {
    queryInput.value = '';
    hideResults();
    hideError();
    queryInput.focus();
}

// Copy to Clipboard
window.copyToClipboard = function(elementId) {
    const element = document.getElementById(elementId);
    const text = element.textContent;

    navigator.clipboard.writeText(text).then(() => {
        // Show temporary success message
        const btn = event.target.closest('button');
        const originalText = btn.textContent;

        const checkIcon = document.createElement('i');
        checkIcon.className = 'fas fa-check';
        btn.textContent = ' Copied!';
        btn.insertBefore(checkIcon, btn.firstChild);
        btn.style.background = 'var(--success-color)';

        setTimeout(() => {
            btn.textContent = originalText;
            btn.style.background = '';
        }, 2000);
    });
}

// UI Helper Functions
function showLoading() {
    loadingState.style.display = 'block';
}

function hideLoading() {
    loadingState.style.display = 'none';
}

function showResults() {
    resultsSection.style.display = 'block';
}

function hideResults() {
    resultsSection.style.display = 'none';
    document.getElementById('explainResults').style.display = 'none';
}

function showError(message) {
    errorDisplay.style.display = 'flex';
    document.getElementById('errorMessage').textContent = message;
}

function hideError() {
    errorDisplay.style.display = 'none';
}

// Auto-save query to localStorage
queryInput.addEventListener('input', () => {
    localStorage.setItem('lastQuery', queryInput.value);
});

// Restore last query on load
const lastQuery = localStorage.getItem('lastQuery');
if (lastQuery) {
    queryInput.value = lastQuery;
}
