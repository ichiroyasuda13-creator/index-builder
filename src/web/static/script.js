document.addEventListener('DOMContentLoaded', () => {
    const tabsContainer = document.getElementById('category-tabs');
    const contentArea = document.getElementById('content-area');
    const refreshBtn = document.getElementById('refresh-btn');

    let currentData = [];

    // Helper to format currency
    const formatCurrency = (val) => {
        if (val === undefined || val === null) return '-';
        return new Intl.NumberFormat('ja-JP', { style: 'currency', currency: 'JPY' }).format(val);
    };

    // Helper to format number
    const formatNumber = (val, decimals = 2) => {
        if (val === undefined || val === null) return '-';
        return val.toLocaleString(undefined, { minimumFractionDigits: decimals, maximumFractionDigits: decimals });
    };

    function renderTabs(categories) {
        tabsContainer.innerHTML = '';
        categories.forEach((cat, index) => {
            const btn = document.createElement('button');
            btn.className = `tab-btn ${index === 0 ? 'active' : ''}`;
            btn.textContent = cat;
            btn.onclick = () => {
                document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
                btn.classList.add('active');
                renderTable(cat);
            };
            tabsContainer.appendChild(btn);
        });
    }

    function renderTable(category) {
        contentArea.innerHTML = '';
        const filteredData = currentData.filter(item => item.category === category);

        if (filteredData.length === 0) {
            contentArea.innerHTML = '<div class="loading">No data in this category.</div>';
            return;
        }

        const tableContainer = document.createElement('div');
        tableContainer.className = 'table-container';

        let html = `
            <table>
                <thead>
                    <tr>
                        <th>Ticker</th>
                        <th>Name / Index</th>
                        <th class="text-right">Price</th>
                        <th class="text-right">Change</th>
                        <th class="text-right">% Change</th>
                        <th>AUM</th>
                    </tr>
                </thead>
                <tbody>
        `;

        filteredData.forEach(item => {
            const changeClass = item.change > 0 ? 'text-green' : (item.change < 0 ? 'text-red' : '');
            const sign = item.change > 0 ? '+' : '';

            html += `
                <tr>
                    <td class="ticker-cell">${item.ticker}</td>
                    <td>
                        <div class="font-medium">${item.name}</div>
                        <div class="text-xs text-secondary">${item.index_name}</div>
                    </td>
                    <td class="text-right font-mono">${formatNumber(item.price, 0)}</td>
                    <td class="text-right font-mono ${changeClass}">${sign}${formatNumber(item.change, 0)}</td>
                    <td class="text-right font-mono ${changeClass}">${sign}${formatNumber(item.change_percent, 2)}%</td>
                    <td class="aum-cell">${item.aum}</td>
                </tr>
            `;
        });

        html += `</tbody></table>`;
        tableContainer.innerHTML = html;
        contentArea.appendChild(tableContainer);
    }

    function fetchData() {
        contentArea.innerHTML = '<div class="loading">Loading data...</div>';
        fetch('/api/etfs')
            .then(res => res.json())
            .then(data => {
                currentData = data;
                // Get unique categories
                const categories = [...new Set(data.map(item => item.category))];
                // Sort categories to custom order if needed, but standard sort is fine for now

                // Ensure "Uncategorized" is last if it exists
                const sortedCategories = categories.sort((a, b) => {
                    if (a === 'Uncategorized') return 1;
                    if (b === 'Uncategorized') return -1;
                    return a.localeCompare(b);
                });

                renderTabs(sortedCategories);
                if (sortedCategories.length > 0) {
                    renderTable(sortedCategories[0]);
                } else {
                    contentArea.innerHTML = '<div class="loading">No data found.</div>';
                }
            })
            .catch(err => {
                console.error(err);
                contentArea.innerHTML = '<div class="loading">Error loading data.</div>';
            });
    }

    refreshBtn.onclick = () => {
        refreshBtn.disabled = true;
        refreshBtn.textContent = 'Refreshing...';
        fetch('/api/etfs/refresh')
            .then(res => res.json())
            .then(() => {
                fetchData();
                refreshBtn.disabled = false;
                refreshBtn.textContent = 'Refresh Data';
            });
    };

    fetchData();
});
