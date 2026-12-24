const INK = '#22262a', MUTED = '#5f6670', GRID = '#e3dfd6';
const FONT = {family: 'Inter'};
const usd = v => '$' + Math.round(v).toLocaleString();
// categorical, fixed order (validated); oldest decade gets slot 1
const SERIES = ['#257de0', '#f47230', '#00b894', '#f2a600', '#ee7fac', '#008a17', '#6a4ce2', '#ec4647'];

function axes(xTitle) {
    const tick = {color: MUTED, font: {...FONT, size: 12}};
    return {
        x: {type: 'category', grid: {color: GRID, lineWidth: 0.5}, ticks: tick,
            title: {display: true, text: xTitle, color: INK, font: {...FONT, size: 13}}},
        y: {grid: {color: GRID, lineWidth: 0.5}, ticks: {...tick, callback: usd},
            title: {display: true, text: 'Median annual earnings (2025 $)', color: INK, font: {...FONT, size: 13}}},
    };
}

// measure legend text with Inter, not the fallback font
const fonts = document.fonts.ready;

const legend = {position: 'top', labels: {color: INK, font: {...FONT, size: 12}, usePointStyle: true, pointStyle: 'circle', boxWidth: 8, boxHeight: 8, padding: 16}};

fonts.then(() => fetch('/bls/cohort-data').then(r => r.json()).then(({labels, datasets}) => {
    new Chart(document.getElementById('blsCohortChart'), {
        type: 'line',
        data: {
            labels,
            datasets: datasets.map((d, i) => {
                const c = SERIES[i % SERIES.length];
                return {...d, borderColor: c, backgroundColor: c, borderWidth: 2, pointRadius: 4, pointHoverRadius: 6};
            }),
        },
        options: {
            responsive: true, maintainAspectRatio: false,
            interaction: {mode: 'nearest', intersect: false},
            plugins: {
                legend,
                tooltip: {callbacks: {label: c => `${c.dataset.label}, in ${c.raw.year}: ${usd(c.raw.y)}`}},
            },
            scales: axes('Age group'),
        },
    });
})).catch(e => console.error('cohort chart:', e));

fonts.then(() => fetch('/bls/chart-data').then(r => r.json()).then(datasets => {
    new Chart(document.getElementById('blsMedianIncomeChart'), {
        type: 'line',
        data: {datasets: datasets.map(d => ({...d, borderWidth: 2, pointRadius: 0, pointHoverRadius: 5}))},
        options: {
            responsive: true, maintainAspectRatio: false,
            interaction: {mode: 'index', intersect: false},
            plugins: {legend, tooltip: {callbacks: {label: c => `${c.dataset.label}: ${usd(c.raw.y)}`}}},
            scales: axes('Year'),
        },
    });
})).catch(e => console.error('age chart:', e));

fonts.then(() => fetch('/bls/housing-data').then(r => r.json()).then(rows => {
    new Chart(document.getElementById('blsHousingChart'), {
        type: 'bar',
        data: {
            labels: rows.map(r => `Born ${r.birth_decade}s`),
            datasets: [{data: rows.map(r => r.payment_share_pct), backgroundColor: '#2f6b5a', borderRadius: 4, maxBarThickness: 56}],
        },
        options: {
            responsive: true, maintainAspectRatio: false,
            plugins: {
                legend: {display: false},
                tooltip: {callbacks: {
                    title: c => `${c[0].label}, age 25 to 34 in ${rows[c[0].dataIndex].year}`,
                    label: c => {
                        const r = rows[c.dataIndex];
                        return [`${r.payment_share_pct}% of earnings`, `Median home ${usd(r.median_home_price)} at ${r.mortgage_rate}%`,
                                `Payment ${usd(r.annual_payment)}/yr vs earnings ${usd(r.annual_earnings)}/yr`];
                    },
                }},
            },
            scales: {
                x: {grid: {display: false}, ticks: {color: MUTED, font: {...FONT, size: 12}}},
                y: {beginAtZero: true, grid: {color: GRID, lineWidth: 0.5}, ticks: {color: MUTED, font: {...FONT, size: 12}, callback: v => v + '%'},
                    title: {display: true, text: 'Mortgage payment, % of earnings', color: INK, font: {...FONT, size: 13}}},
            },
        },
    });
})).catch(e => console.error('housing chart:', e));

fonts.then(() => fetch('/bls/childcare-data').then(r => r.json()).then(rows => {
    const line = (label, key, color, dash) => ({label, data: rows.map(r => r[key]), borderColor: color, backgroundColor: color,
        borderWidth: 2, borderDash: dash, pointRadius: 0, pointHoverRadius: 5, tension: 0.1});
    new Chart(document.getElementById('blsChildcareChart'), {
        type: 'line',
        data: {
            labels: rows.map(r => String(r.year)),
            datasets: [line('Day care and preschool prices', 'childcare_index', SERIES[1]),
                       line('Earnings, ages 25 to 34', 'earnings_25_34_index', SERIES[0]),
                       line('All prices', 'all_items_index', MUTED, [4, 4])],
        },
        options: {
            responsive: true, maintainAspectRatio: false,
            interaction: {mode: 'index', intersect: false},
            plugins: {legend, tooltip: {callbacks: {label: c => `${c.dataset.label}: ${(c.raw / 100).toFixed(2)}x`}}},
            scales: {...axes('Year'), y: {...axes('Year').y, ticks: {color: MUTED, font: {...FONT, size: 12}, callback: v => (v / 100) + 'x'},
                     title: {display: true, text: 'Growth since 1991', color: INK, font: {...FONT, size: 13}}}},
        },
    });
})).catch(e => console.error('childcare chart:', e));
