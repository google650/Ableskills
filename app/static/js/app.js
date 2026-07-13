/* app.js — AbleSkills Bookings */

// ─── Payment status badge toggle (bookings list) ─────────────────────────────
document.querySelectorAll('.toggle-payment').forEach(function (badge) {
  badge.addEventListener('click', async function () {
    const id = badge.dataset.id;
    if (!id) return;
    try {
      const res = await fetch('/bookings/' + id + '/toggle-payment', { method: 'POST' });
      if (!res.ok) return;
      const data = await res.json();
      if (data.payment_received) {
        badge.textContent = 'Paid';
        badge.className = 'badge toggle-payment bg-success';
      } else {
        badge.textContent = 'Unpaid';
        badge.className = 'badge toggle-payment bg-warning text-dark';
      }
    } catch (e) {
      console.error('Toggle failed:', e);
    }
  });
});
