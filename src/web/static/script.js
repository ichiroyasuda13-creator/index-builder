document.addEventListener('DOMContentLoaded', () => {
    const tableBody = document.getElementById('etf-table-body');
    const tableContainer = document.querySelector('.table-container');

    // Show loading state
    tableBody.innerHTML = '<tr><td colspan="4" class="loading">Loading ETF data...</td></tr>';

    fetch('/api/etfs')
        .then(response => response.json())
        .then(data => {
            tableBody.innerHTML = ''; // Clear loading

            if (data.length === 0) {
                tableBody.innerHTML = '<tr><td colspan="4" class="loading">No ETF data found. Please run the scraper first.</td></tr>';
                return;
            }

            data.forEach(etf => {
                const row = document.createElement('tr');

                row.innerHTML = `
                    <td class="ticker-cell">${etf.ticker}</td>
                    <td>${etf.name}</td>
                    <td class="aum-cell">${etf.aum}</td>
                    <td>${etf.currency}</td>
                `;

                tableBody.appendChild(row);
            });
        })
        .catch(error => {
            console.error('Error fetching data:', error);
            tableBody.innerHTML = '<tr><td colspan="4" class="loading">Error loading data. Please try again later.</td></tr>';
        });
});
