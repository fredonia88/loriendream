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

const legend = {position: 'top', labels: {color: INK, font: {...FONT, size: 12}, usePointStyle: true, pointStyle: 'circle', boxWidth: 8, boxHeight: 8, padding: 16}};

fetch('/bls/cohort-data').then(r => r.json()).then(({labels, datasets}) => {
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
}).catch(e => console.error('cohort chart:', e));

fetch('/bls/chart-data').then(r => r.json()).then(datasets => {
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
}).catch(e => console.error('age chart:', e));
