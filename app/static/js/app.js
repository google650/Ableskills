/* app.js — AbleSkills Sales Reporter */

// ─── Live total on the report entry form ─────────────────────────────────────
function updateTotal() {
  const inputs = document.querySelectorAll('input.qty-input');
  let total = 0;
  inputs.forEach(function (el) {
    total += Math.max(0, parseInt(el.value || '0', 10));
  });
  const el = document.getElementById('units-total');
  if (el) el.textContent = total;
}

document.querySelectorAll('input.qty-input').forEach(function (el) {
  el.addEventListener('input', updateTotal);
});
updateTotal();

// ─── Active/Inactive badge toggle (catalog list) ─────────────────────────────
document.querySelectorAll('.toggle-active').forEach(function (badge) {
  badge.addEventListener('click', async function () {
    const id = badge.dataset.id;
    if (!id) return;
    try {
      const res = await fetch('/catalog/' + id + '/toggle', { method: 'POST' });
      if (!res.ok) return;
      const data = await res.json();
      if (data.is_active) {
        badge.textContent = 'Active';
        badge.className = 'badge toggle-active bg-success';
        // Remove inactive styling from parent row
        const row = badge.closest('tr');
        if (row) row.classList.remove('product-inactive');
      } else {
        badge.textContent = 'Inactive';
        badge.className = 'badge toggle-active bg-secondary';
        const row = badge.closest('tr');
        if (row) row.classList.add('product-inactive');
      }
    } catch (e) {
      console.error('Toggle failed:', e);
    }
  });
});

// ─── Chart.js initialisation (dashboard only) ────────────────────────────────
if (typeof weeklyData !== 'undefined' && typeof Chart !== 'undefined') {
  // Weekly line chart
  const weeklyCtx = document.getElementById('weeklyChart');
  if (weeklyCtx && weeklyData.labels.length > 0) {
    new Chart(weeklyCtx, {
      type: 'line',
      data: {
        labels: weeklyData.labels,
        datasets: [{
          label: 'Units Sold',
          data: weeklyData.values,
          fill: true,
          tension: 0.3,
          borderColor: '#0d6efd',
          backgroundColor: 'rgba(13, 110, 253, 0.08)',
          pointBackgroundColor: '#0d6efd',
          pointRadius: 4,
        }]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: { legend: { display: false } },
        scales: {
          y: {
            beginAtZero: true,
            ticks: { precision: 0 }
          }
        }
      }
    });
  }

  // Product bar chart
  const productCtx = document.getElementById('productChart');
  if (productCtx && productData.labels.length > 0) {
    new Chart(productCtx, {
      type: 'bar',
      data: {
        labels: productData.labels,
        datasets: [{
          label: 'Total Units',
          data: productData.values,
          backgroundColor: 'rgba(13, 110, 253, 0.75)',
          borderColor: '#0d6efd',
          borderWidth: 1,
          borderRadius: 4,
        }]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        indexAxis: 'y',
        plugins: { legend: { display: false } },
        scales: {
          x: {
            beginAtZero: true,
            ticks: { precision: 0 }
          }
        }
      }
    });
  }
}
